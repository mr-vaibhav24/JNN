-- JNN database design v2.0: tables. Run once, as a superuser, on an EMPTY database.
-- Order: 01_schema.sql -> 02_functions.sql -> 03_security.sql -> tests/
\set ON_ERROR_STOP on
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;     -- fuzzy colony search
CREATE EXTENSION IF NOT EXISTS btree_gist;  -- no-overlap rules on dates

-- Roles have no passwords here. Deployment adds LOGIN and passwords from secrets.
DO $$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['jnn_owner','jnn_definer','jnn_app','jnn_public','jnn_jobs'] LOOP
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = r) THEN EXECUTE format('CREATE ROLE %I NOLOGIN', r); END IF;
  END LOOP;
END $$;
ALTER ROLE jnn_definer BYPASSRLS;           -- only owns reviewed functions; nobody logs in as it

CREATE SCHEMA jnn;
SET search_path = jnn, public;

CREATE TYPE user_role AS ENUM ('DEV_ADMIN','NIGAM_ADMIN','PARSHAD','WORKER');
CREATE TYPE ticket_status AS ENUM ('TODO','IN_PROGRESS','PENDING_APPROVAL','REOPENED','CLOSED','AUTO_CLOSED','DUPLICATE');
CREATE TYPE ticket_priority AS ENUM ('LOW','MEDIUM','HIGH','CRITICAL');
CREATE TYPE ticket_source AS ENUM ('WEB_GUEST','VOICE_AI_WEB','VOICE_AI_PSTN','WHATSAPP','STAFF');

-- ---------- 1. Geography ----------
CREATE TABLE zones (
  id smallint PRIMARY KEY, code text NOT NULL UNIQUE, name text NOT NULL, name_hi text);
CREATE TABLE delimitations (              -- each official redrawing of wards
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL UNIQUE, valid_during daterange NOT NULL,
  EXCLUDE USING gist (valid_during WITH &&));
CREATE TABLE wards (                      -- one row per ward PER delimitation
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  delimitation_id int NOT NULL REFERENCES delimitations,
  ward_no smallint NOT NULL CHECK (ward_no > 0),
  zone_id smallint NOT NULL REFERENCES zones,
  name text NOT NULL, name_hi text,
  boundary geometry(MultiPolygon,4326) CHECK (boundary IS NULL OR ST_IsValid(boundary)),
  boundary_source text,
  UNIQUE (delimitation_id, ward_no));
CREATE INDEX ON wards USING gist (boundary);
CREATE TABLE localities (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ward_id int NOT NULL REFERENCES wards, name text NOT NULL, name_hi text,
  UNIQUE (ward_id, name));                -- one colony may span several wards
CREATE INDEX ON localities USING gin (name gin_trgm_ops);

-- ---------- 2. Staff ----------
CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  role user_role NOT NULL, full_name text NOT NULL,
  phone text NOT NULL UNIQUE, email text UNIQUE, password_hash text,
  is_active boolean NOT NULL DEFAULT true, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE parshad_terms (              -- who represented which ward, and when
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES users, ward_id int NOT NULL REFERENCES wards,
  during daterange NOT NULL, profile jsonb NOT NULL DEFAULT '{}',
  EXCLUDE USING gist (ward_id WITH =, during WITH &&),
  EXCLUDE USING gist (user_id WITH =, during WITH &&));
CREATE TABLE worker_profiles (            -- same id as users: there is only one worker id
  user_id uuid PRIMARY KEY REFERENCES users, ward_id int NOT NULL REFERENCES wards,
  is_available boolean NOT NULL DEFAULT true,
  max_open smallint NOT NULL DEFAULT 20 CHECK (max_open > 0));
CREATE INDEX ON worker_profiles (ward_id);
CREATE TABLE refresh_sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users,
  token_hash bytea NOT NULL UNIQUE, expires_at timestamptz NOT NULL, revoked_at timestamptz);
CREATE TABLE otp_challenges (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), mobile_hash bytea NOT NULL,
  purpose text NOT NULL CHECK (purpose IN ('LOGIN','TRACK','FILE','ERASE')),
  code_hash bytea NOT NULL, attempts smallint NOT NULL DEFAULT 0 CHECK (attempts <= 3),
  expires_at timestamptz NOT NULL, used_at timestamptz);

-- ---------- 3. Categories and deadlines ----------
CREATE TABLE categories (                 -- level 1 = category, 2 and 3 = sub-categories
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  parent_id int REFERENCES categories, level smallint NOT NULL CHECK (level BETWEEN 1 AND 3),
  code text NOT NULL UNIQUE, name_en text NOT NULL, name_hi text NOT NULL,
  is_active boolean NOT NULL DEFAULT true, CHECK ((level = 1) = (parent_id IS NULL)));
CREATE TABLE worker_skills (
  user_id uuid REFERENCES worker_profiles, category_id int REFERENCES categories,
  PRIMARY KEY (user_id, category_id));
CREATE INDEX ON worker_skills (category_id);
CREATE TABLE sla_policies (
  category_id int REFERENCES categories, priority ticket_priority,
  reminder1_min int NOT NULL, reminder2_min int NOT NULL,
  escalate_min int NOT NULL, nigam_after_escalation_min int NOT NULL DEFAULT 4320,
  round_the_clock boolean NOT NULL DEFAULT false,
  PRIMARY KEY (category_id, priority),
  CHECK (0 < reminder1_min AND reminder1_min < reminder2_min AND reminder2_min < escalate_min));
CREATE TABLE working_hours (
  weekday smallint PRIMARY KEY CHECK (weekday BETWEEN 0 AND 6),  -- 0 = Sunday
  opens time NOT NULL, closes time NOT NULL, CHECK (opens < closes));
CREATE TABLE holidays (day date PRIMARY KEY, name text NOT NULL);

-- ---------- 4. Citizens ----------
CREATE TABLE citizens (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), full_name text NOT NULL,
  mobile_enc bytea NOT NULL,              -- AES-256-GCM, done in the API
  mobile_hash bytea NOT NULL UNIQUE,      -- HMAC, for exact search only
  created_at timestamptz NOT NULL DEFAULT now(), erased_at timestamptz);
CREATE TABLE consents (                   -- proof of what was agreed, and when
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  citizen_id uuid NOT NULL REFERENCES citizens,
  purpose text NOT NULL CHECK (purpose IN ('COMPLAINT','DIRECTORY','CALL_RECORDING','AI_TRAINING','SURVEY')),
  notice_version text NOT NULL, language text NOT NULL, channel text NOT NULL,
  given_at timestamptz NOT NULL DEFAULT now(), withdrawn_at timestamptz);
CREATE INDEX ON consents (citizen_id, purpose);
CREATE TABLE directory_entries (          -- ward-specific details; exists only with consent
  citizen_id uuid REFERENCES citizens, ward_id int REFERENCES wards,
  colony text, address text, last_contacted_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (ward_id, citizen_id));
CREATE INDEX ON directory_entries (citizen_id);

-- ---------- 5. Complaints ----------
CREATE SEQUENCE ticket_no_seq START 12130;
CREATE TABLE tickets (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ticket_code text NOT NULL UNIQUE DEFAULT 'JNN-' || lpad(nextval('jnn.ticket_no_seq')::text, 7, '0'),
  idempotency_key uuid NOT NULL UNIQUE,   -- pressing Submit twice makes one ticket
  ward_id int NOT NULL REFERENCES wards, citizen_id uuid NOT NULL REFERENCES citizens,
  worker_id uuid REFERENCES worker_profiles, category_id int NOT NULL REFERENCES categories,
  subcategory1_id int REFERENCES categories, subcategory2_id int REFERENCES categories,
  source ticket_source NOT NULL, priority ticket_priority NOT NULL DEFAULT 'MEDIUM',
  status ticket_status NOT NULL DEFAULT 'TODO',
  description text NOT NULL, colony text, address text NOT NULL, landmark text,
  location geometry(Point,4326), duplicate_of uuid REFERENCES tickets,
  reminder_count smallint NOT NULL DEFAULT 0 CHECK (reminder_count BETWEEN 0 AND 2),
  escalation_level smallint NOT NULL DEFAULT 0 CHECK (escalation_level BETWEEN 0 AND 2), -- 1 Parshad, 2 Nigam
  needs_worker boolean NOT NULL DEFAULT false, reopen_count smallint NOT NULL DEFAULT 0,
  reminder1_at timestamptz, reminder2_at timestamptz, escalate_at timestamptz, nigam_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
  closed_at timestamptz,
  CHECK ((status = 'DUPLICATE') = (duplicate_of IS NOT NULL)),
  CHECK (duplicate_of IS DISTINCT FROM id),
  CHECK ((status IN ('CLOSED','AUTO_CLOSED','DUPLICATE')) = (closed_at IS NOT NULL)));
CREATE INDEX ON tickets (ward_id, status, created_at DESC);
CREATE INDEX ON tickets (worker_id) WHERE closed_at IS NULL;
CREATE INDEX ON tickets (citizen_id);
CREATE INDEX ON tickets USING gist (location);
CREATE INDEX ON tickets (escalate_at) WHERE status IN ('TODO','IN_PROGRESS','REOPENED');
CREATE TABLE ticket_events (              -- history; can be added to, never edited
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ticket_id uuid NOT NULL REFERENCES tickets, kind text NOT NULL,
  from_status ticket_status, to_status ticket_status,
  actor_id uuid REFERENCES users, actor_kind text NOT NULL, note text,
  created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX ON ticket_events (ticket_id, id);
CREATE TABLE attachments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ticket_id uuid NOT NULL REFERENCES tickets,
  kind text NOT NULL CHECK (kind IN ('COMPLAINT','BEFORE','AFTER','VOICE_NOTE')),
  object_key text NOT NULL UNIQUE, mime_type text NOT NULL, size_bytes int NOT NULL CHECK (size_bytes > 0),
  location geometry(Point,4326), uploaded_by uuid REFERENCES users,
  created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE INDEX ON attachments (ticket_id);
CREATE TABLE approval_requests (          -- a new row every time work is submitted
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ticket_id uuid NOT NULL REFERENCES tickets,
  token_hash bytea NOT NULL UNIQUE, created_at timestamptz NOT NULL DEFAULT now(),
  remind_at timestamptz NOT NULL DEFAULT now() + interval '24 hours', reminded_at timestamptz,
  auto_close_at timestamptz NOT NULL DEFAULT now() + interval '72 hours',
  decision text CHECK (decision IN ('APPROVED','REJECTED','NO_RESPONSE','CANCELLED')), decided_at timestamptz,
  rating smallint CHECK (rating BETWEEN 1 AND 5), feedback text,
  CHECK ((decision IS NULL) = (decided_at IS NULL)));
CREATE UNIQUE INDEX one_open_approval ON approval_requests (ticket_id) WHERE decision IS NULL;
CREATE TABLE ticket_transfers (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ticket_id uuid NOT NULL REFERENCES tickets,
  from_ward_id int NOT NULL REFERENCES wards, to_ward_id int NOT NULL REFERENCES wards,
  requested_by uuid NOT NULL REFERENCES users, reason text NOT NULL,
  state text NOT NULL DEFAULT 'REQUESTED' CHECK (state IN ('REQUESTED','APPROVED','REJECTED')),
  decided_by uuid REFERENCES users, created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (from_ward_id <> to_ward_id));
CREATE UNIQUE INDEX one_open_transfer ON ticket_transfers (ticket_id) WHERE state = 'REQUESTED';

-- ---------- 6. Messages and alerts ----------
CREATE TABLE notifications (              -- outbox: saved with the ticket, sent afterwards
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ticket_id uuid REFERENCES tickets, user_id uuid REFERENCES users, citizen_id uuid REFERENCES citizens,
  template text NOT NULL, payload jsonb NOT NULL DEFAULT '{}', dedupe_key text NOT NULL UNIQUE,
  send_after timestamptz NOT NULL DEFAULT now(), attempts smallint NOT NULL DEFAULT 0,
  sent_at timestamptz, last_error text,
  CHECK (num_nonnulls(user_id, citizen_id) = 1));
CREATE INDEX ON notifications (send_after) WHERE sent_at IS NULL;
CREATE TABLE message_threads (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ward_id int REFERENCES wards, ticket_id uuid REFERENCES tickets,
  title text NOT NULL, is_broadcast boolean NOT NULL DEFAULT false, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE thread_members (
  thread_id uuid REFERENCES message_threads, user_id uuid REFERENCES users, PRIMARY KEY (thread_id, user_id));
CREATE TABLE messages (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, thread_id uuid NOT NULL REFERENCES message_threads,
  sender_id uuid NOT NULL REFERENCES users, body text NOT NULL, voice_object_key text,
  created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX ON messages (thread_id, id);

-- ---------- 7. Public work, surveys, goals ----------
CREATE TABLE ward_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ward_id int NOT NULL REFERENCES wards,
  created_by uuid NOT NULL REFERENCES users, title text NOT NULL, description text NOT NULL,
  event_date date NOT NULL, photo_keys text[] NOT NULL DEFAULT '{}',
  is_published boolean NOT NULL DEFAULT false, is_featured boolean NOT NULL DEFAULT false);
CREATE TABLE surveys (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), slug text NOT NULL UNIQUE, title text NOT NULL,
  ward_id int REFERENCES wards, zone_id smallint REFERENCES zones, -- both empty = whole city
  questions jsonb NOT NULL, opens_at timestamptz NOT NULL, closes_at timestamptz NOT NULL,
  created_by uuid NOT NULL REFERENCES users, CHECK (opens_at < closes_at),
  CHECK (num_nonnulls(ward_id, zone_id) <= 1));
CREATE TABLE survey_responses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), survey_id uuid NOT NULL REFERENCES surveys,
  ward_id int NOT NULL REFERENCES wards, citizen_id uuid REFERENCES citizens,
  answers jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX ON survey_responses (survey_id);
CREATE TABLE ward_goals (
  ward_id int REFERENCES wards, month date CHECK (extract(day FROM month) = 1),
  target_resolved int NOT NULL CHECK (target_resolved >= 0), PRIMARY KEY (ward_id, month));

-- ---------- 8. Neha calls, audit, privacy ----------
CREATE TABLE ai_calls (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ticket_id uuid REFERENCES tickets,
  ward_id int REFERENCES wards,           -- empty if the call ended before the ward was known
  direction text NOT NULL CHECK (direction IN ('INBOUND','OUTBOUND_REMINDER')),
  channel text NOT NULL CHECK (channel IN ('WEBRTC','PSTN')),
  recording_consent boolean NOT NULL DEFAULT false, training_consent boolean NOT NULL DEFAULT false,
  audio_key text, transcript text, extracted jsonb, duration_sec int,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (audio_key IS NULL OR recording_consent));
CREATE INDEX ON ai_calls (ward_id);
CREATE TABLE audit_log (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, actor_id uuid REFERENCES users,
  action text NOT NULL, target_type text, target_id text, details jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE erasure_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), citizen_id uuid NOT NULL REFERENCES citizens,
  state text NOT NULL DEFAULT 'REQUESTED' CHECK (state IN ('REQUESTED','DONE','REFUSED')),
  reason text, requested_at timestamptz NOT NULL DEFAULT now(), completed_at timestamptz);
CREATE TABLE retention_policies (
  data_type text PRIMARY KEY, keep_days int NOT NULL CHECK (keep_days > 0), approved_by text);
