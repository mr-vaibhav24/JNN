-- Call-back requests from citizens (JNN-032) and reminder calls to staff (JNN-033).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- ---------- call-back requests ----------
-- A row is deleted when the person was reached, after 3 tries, or after 30 days.
CREATE TABLE callbacks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ward_id int NOT NULL REFERENCES wards,
  name text NOT NULL CHECK (length(name) BETWEEN 2 AND 100), mobile_enc bytea NOT NULL,
  mobile_hash bytea NOT NULL UNIQUE,           -- one waiting request for each number
  language text NOT NULL CHECK (language IN ('en','hi')), tries smallint NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX ON callbacks (ward_id, created_at);
ALTER TABLE callbacks OWNER TO jnn_owner;
ALTER TABLE callbacks ENABLE ROW LEVEL SECURITY;
ALTER TABLE callbacks FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON callbacks TO jnn_definer;
GRANT SELECT (id, ward_id, name, language, tries, created_at) ON callbacks TO jnn_app;  -- not the number
CREATE POLICY p ON callbacks FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id));

CREATE FUNCTION callback_ask(p_name text, p_enc bytea, p_hash bytea, p_ward int, p_language text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT EXISTS (SELECT FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=p_ward AND d.valid_during @> today_ist())
    THEN RAISE EXCEPTION 'ward is not current'; END IF;
  -- A second request changes nothing: a stranger must not be able to move somebody's request.
  INSERT INTO callbacks(name,mobile_enc,mobile_hash,ward_id,language) VALUES (p_name,p_enc,p_hash,p_ward,p_language)
    ON CONFLICT (mobile_hash) DO NOTHING;
END $$;
CREATE FUNCTION callback_number(p_id uuid) RETURNS bytea LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c callbacks;
BEGIN
  SELECT * INTO c FROM callbacks WHERE id=p_id;
  IF NOT FOUND OR NOT (ctx_admin() OR ctx_parshad_of(c.ward_id)) THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'CALLBACK_NUMBER_SEEN','callback',p_id::text);
  RETURN c.mobile_enc;
END $$;
CREATE FUNCTION callback_done(p_id uuid, p_reached boolean) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c callbacks;
BEGIN
  SELECT * INTO c FROM callbacks WHERE id=p_id FOR UPDATE;
  IF NOT FOUND OR NOT (ctx_admin() OR ctx_parshad_of(c.ward_id)) THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF p_reached OR c.tries >= 2 THEN DELETE FROM callbacks WHERE id=p_id;
  ELSE UPDATE callbacks SET tries=tries+1 WHERE id=p_id; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id)
    VALUES (ctx_user(),CASE WHEN p_reached THEN 'CALLBACK_REACHED' ELSE 'CALLBACK_NO_ANSWER' END,'callback',p_id::text);
END $$;
CREATE FUNCTION callbacks_clear() RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ DELETE FROM callbacks WHERE created_at < now()-interval '30 days' $$;

-- Asking for deletion also removes a waiting call-back.
CREATE OR REPLACE FUNCTION privacy_ask_erase(p_mobile_hash bytea, p_cancel_open boolean) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c uuid; gone boolean;
BEGIN
  IF p_cancel_open IS NULL THEN RAISE EXCEPTION 'decision needed'; END IF;
  DELETE FROM callbacks WHERE mobile_hash=p_mobile_hash;
  gone := FOUND;
  SELECT id INTO c FROM citizens WHERE mobile_hash=p_mobile_hash FOR UPDATE;
  IF NOT FOUND THEN RETURN gone; END IF;
  -- Directory permission ends at once, even if a complaint is still open.
  PERFORM privacy_leave_directory(p_mobile_hash);
  INSERT INTO erasure_requests(citizen_id,cancel_open) VALUES (c,p_cancel_open)
    ON CONFLICT (citizen_id) WHERE state='REQUESTED' DO UPDATE SET cancel_open=erasure_requests.cancel_open OR EXCLUDED.cancel_open;
  RETURN true;
END $$;

-- ---------- reminder calls ----------
CREATE TABLE reminder_calls (
  notification_id bigint PRIMARY KEY REFERENCES notifications ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES users, ticket_id uuid NOT NULL REFERENCES tickets,
  attempts smallint NOT NULL DEFAULT 0, call_after timestamptz NOT NULL DEFAULT now(), created_at timestamptz NOT NULL DEFAULT now(),
  done_at timestamptz, failed_at timestamptz, skipped_at timestamptz);
CREATE INDEX ON reminder_calls (call_after) WHERE done_at IS NULL AND failed_at IS NULL AND skipped_at IS NULL;
CREATE INDEX ON reminder_calls (user_id, done_at);
ALTER TABLE reminder_calls OWNER TO jnn_owner;
ALTER TABLE reminder_calls ENABLE ROW LEVEL SECURITY;
ALTER TABLE reminder_calls FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON reminder_calls TO jnn_definer;

-- Only the two serious steps make a call: the worker's second reminder, and the Parshad's turn.
CREATE FUNCTION _plan_reminder_call() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  INSERT INTO reminder_calls(notification_id,user_id,ticket_id) VALUES (NEW.id,NEW.user_id,NEW.ticket_id);
  RETURN NULL;
END $$;
CREATE TRIGGER plan_reminder_call AFTER INSERT ON notifications FOR EACH ROW
  WHEN (NEW.template IN ('REMINDER_2','ESCALATED') AND NEW.user_id IS NOT NULL AND NEW.ticket_id IS NOT NULL)
  EXECUTE FUNCTION _plan_reminder_call();

CREATE FUNCTION is_call_time(p_at timestamptz) RETURNS boolean LANGUAGE sql IMMUTABLE SET search_path = pg_catalog AS
$$ SELECT (p_at AT TIME ZONE 'Asia/Kolkata')::time >= time '08:00' AND (p_at AT TIME ZONE 'Asia/Kolkata')::time < time '21:00' $$;

-- One call for each person, about all their late complaints, and at most one in 2 hours.
CREATE FUNCTION reminder_calls_claim(p_people int, p_now timestamptz DEFAULT now())
RETURNS TABLE(user_id uuid, phone text, calls bigint[], complaints bigint, first_code text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
#variable_conflict use_column
BEGIN
  IF NOT is_call_time(p_now) THEN RETURN; END IF;
  UPDATE reminder_calls r SET skipped_at=now()
  FROM tickets t, users u, notifications n
  WHERE t.id=r.ticket_id AND u.id=r.user_id AND n.id=r.notification_id
    AND r.done_at IS NULL AND r.failed_at IS NULL AND r.skipped_at IS NULL
    AND (t.status NOT IN ('TODO','IN_PROGRESS','REOPENED') OR NOT u.is_active OR r.created_at < now()-interval '24 hours'
      OR (n.template='REMINDER_2' AND t.worker_id IS DISTINCT FROM r.user_id));
  RETURN QUERY
  WITH people AS (
    SELECT r.user_id FROM reminder_calls r
    WHERE r.done_at IS NULL AND r.failed_at IS NULL AND r.skipped_at IS NULL AND r.call_after<=now()
      AND NOT EXISTS (SELECT FROM reminder_calls o WHERE o.user_id=r.user_id AND o.done_at > now()-interval '2 hours')
    GROUP BY r.user_id ORDER BY min(r.created_at) LIMIT p_people),
  picked AS (
    SELECT r.notification_id FROM reminder_calls r JOIN people p ON p.user_id=r.user_id
    WHERE r.done_at IS NULL AND r.failed_at IS NULL AND r.skipped_at IS NULL AND r.call_after<=now() FOR UPDATE OF r SKIP LOCKED),
  taken AS (
    UPDATE reminder_calls r SET attempts=r.attempts+1, call_after=now()+interval '15 minutes'
    FROM picked WHERE r.notification_id=picked.notification_id RETURNING r.*)
  SELECT k.user_id, u.phone, array_agg(k.notification_id ORDER BY k.notification_id), count(DISTINCT k.ticket_id), min(t.ticket_code)
  FROM taken k JOIN users u ON u.id=k.user_id JOIN tickets t ON t.id=k.ticket_id GROUP BY k.user_id, u.phone;
END $$;
-- After 3 failed tries nobody calls again; the written alerts were sent anyway.
CREATE FUNCTION reminder_call_result(p_calls bigint[], p_ok boolean) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF p_ok THEN
    INSERT INTO ai_calls(direction,channel,ticket_id,ward_id,ended_at)
      SELECT DISTINCT 'OUTBOUND_REMINDER','PSTN',t.id,t.ward_id,now() FROM reminder_calls r JOIN tickets t ON t.id=r.ticket_id
      WHERE r.notification_id=ANY(p_calls) AND r.done_at IS NULL;
  END IF;
  UPDATE reminder_calls SET done_at=CASE WHEN p_ok THEN now() END, failed_at=CASE WHEN NOT p_ok AND attempts>=3 THEN now() END
    WHERE notification_id=ANY(p_calls) AND done_at IS NULL;
END $$;

-- Reminder calls must not be counted as complaints filed by Neha.
CREATE OR REPLACE FUNCTION neha_status() RETURNS TABLE(calls_now bigint, calls_today bigint, calls_month bigint, filed_month bigint, broken_month bigint, seconds_month bigint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT count(*) FILTER (WHERE ended_at IS NULL AND created_at > now()-interval '15 minutes'),
    count(*) FILTER (WHERE (created_at AT TIME ZONE 'Asia/Kolkata')::date = today_ist()),
    count(*), count(ticket_id) FILTER (WHERE direction='INBOUND'),
    count(*) FILTER (WHERE ended_at IS NULL AND created_at <= now()-interval '15 minutes'),
    coalesce(sum(duration_sec),0)
  FROM ai_calls WHERE created_at > now()-interval '30 days' $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('callback_ask','callback_number','callback_done','callbacks_clear','_plan_reminder_call','is_call_time',
      'reminder_calls_claim','reminder_call_result') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION callback_ask(text,bytea,bytea,int,text) TO jnn_public;
GRANT EXECUTE ON FUNCTION callback_number(uuid), callback_done(uuid,boolean) TO jnn_app;
GRANT EXECUTE ON FUNCTION callbacks_clear(), reminder_calls_claim(int,timestamptz), reminder_call_result(bigint[],boolean) TO jnn_jobs;
