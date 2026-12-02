-- JNN functions for login, guest photos, tracking, approval and alerts (JNN-009 to JNN-016).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- Login work has its own account. It can call only the functions granted at the end.
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'jnn_auth') THEN CREATE ROLE jnn_auth NOLOGIN; END IF;
END $$;
GRANT USAGE ON SCHEMA jnn TO jnn_auth;

ALTER TABLE otp_challenges ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
CREATE INDEX ON otp_challenges (mobile_hash, created_at);
ALTER TABLE refresh_sessions ADD COLUMN family_id uuid NOT NULL DEFAULT gen_random_uuid();
CREATE INDEX ON refresh_sessions (family_id);
ALTER TABLE approval_requests ADD COLUMN link_nonce text;  -- useless without the server's secret key

CREATE TABLE rate_limits (
  key text PRIMARY KEY, window_start timestamptz NOT NULL DEFAULT now(), hits int NOT NULL DEFAULT 1);
ALTER TABLE rate_limits OWNER TO jnn_owner;
ALTER TABLE rate_limits ENABLE ROW LEVEL SECURITY;
ALTER TABLE rate_limits FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON rate_limits TO jnn_definer;

-- True = allowed. The API passes a keyed hash, never a plain phone or IP address.
CREATE FUNCTION rate_hit(p_key text, p_max int, p_seconds int) RETURNS boolean
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  INSERT INTO rate_limits AS r(key) VALUES (p_key)
  ON CONFLICT (key) DO UPDATE SET
    hits = CASE WHEN r.window_start < now() - make_interval(secs => p_seconds) THEN 1 ELSE r.hits + 1 END,
    window_start = CASE WHEN r.window_start < now() - make_interval(secs => p_seconds) THEN now() ELSE r.window_start END
  RETURNING hits <= p_max
$$;

-- ---------- login ----------
CREATE FUNCTION auth_find(p_login text) RETURNS TABLE(id uuid, role user_role, password_hash text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT u.id, u.role, u.password_hash FROM users u WHERE u.is_active AND (u.phone = p_login OR u.email = lower(p_login)) $$;

CREATE FUNCTION otp_create(p_mobile_hash bytea, p_purpose text, p_code_hash bytea) RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE i uuid;
BEGIN
  PERFORM pg_advisory_xact_lock(hashtextextended(encode(p_mobile_hash,'hex'), 1));
  IF (SELECT count(*) FROM otp_challenges WHERE mobile_hash=p_mobile_hash AND created_at > now()-interval '15 minutes') >= 3
    THEN RETURN NULL; END IF;
  UPDATE otp_challenges SET used_at=now() WHERE mobile_hash=p_mobile_hash AND purpose=p_purpose AND used_at IS NULL;
  INSERT INTO otp_challenges(mobile_hash,purpose,code_hash,expires_at)
    VALUES (p_mobile_hash,p_purpose,p_code_hash,now()+interval '5 minutes') RETURNING id INTO i;
  RETURN i;
END $$;
-- Returns false on a wrong code, so that the failed try is saved.
CREATE FUNCTION otp_check(p_mobile_hash bytea, p_purpose text, p_code_hash bytea) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE o otp_challenges;
BEGIN
  SELECT * INTO o FROM otp_challenges WHERE mobile_hash=p_mobile_hash AND purpose=p_purpose AND used_at IS NULL
    AND expires_at > now() AND attempts < 3 ORDER BY created_at DESC LIMIT 1 FOR UPDATE;
  IF NOT FOUND THEN RETURN false; END IF;
  IF o.code_hash <> p_code_hash THEN
    UPDATE otp_challenges SET attempts=attempts+1 WHERE id=o.id;
    RETURN false;
  END IF;
  UPDATE otp_challenges SET used_at=now() WHERE id=o.id;
  RETURN true;
END $$;

CREATE FUNCTION session_create(p_user uuid, p_hash bytea) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT EXISTS (SELECT FROM users WHERE id=p_user AND is_active) THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO refresh_sessions(user_id,token_hash,expires_at) VALUES (p_user,p_hash,now()+interval '7 days');
  INSERT INTO audit_log(actor_id,action) VALUES (p_user,'LOGIN');
END $$;
-- Swaps the old token for a new one. If a stolen old token is used later, the whole login ends.
-- Two open tabs may use the same token within 10 seconds.
CREATE FUNCTION session_rotate(p_old bytea, p_new bytea) RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE s refresh_sessions;
BEGIN
  SELECT * INTO s FROM refresh_sessions WHERE token_hash=p_old FOR UPDATE;
  IF NOT FOUND OR s.expires_at <= now() OR NOT EXISTS (SELECT FROM users WHERE id=s.user_id AND is_active) THEN RETURN NULL; END IF;
  IF s.revoked_at IS NOT NULL AND (s.revoked_at <= now()-interval '10 seconds'
      OR NOT EXISTS (SELECT FROM refresh_sessions WHERE family_id=s.family_id AND revoked_at IS NULL)) THEN
    UPDATE refresh_sessions SET revoked_at=now() WHERE family_id=s.family_id AND revoked_at IS NULL;
    RETURN NULL;
  END IF;
  UPDATE refresh_sessions SET revoked_at=now() WHERE id=s.id AND revoked_at IS NULL;
  -- The expiry is copied, so a login always ends after 7 days.
  INSERT INTO refresh_sessions(user_id,token_hash,expires_at,family_id) VALUES (s.user_id,p_new,s.expires_at,s.family_id);
  RETURN s.user_id;
END $$;
CREATE FUNCTION session_end(p_hash bytea) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ UPDATE refresh_sessions SET revoked_at=now() WHERE revoked_at IS NULL
   AND family_id=(SELECT family_id FROM refresh_sessions WHERE token_hash=p_hash) $$;
-- Used only after a correct OTP.
CREATE FUNCTION tickets_of_mobile(p_mobile_hash bytea) RETURNS TABLE(ticket_code text, status ticket_status, created_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT t.ticket_code, t.status, t.created_at FROM tickets t JOIN citizens c ON c.id=t.citizen_id
   WHERE c.mobile_hash=p_mobile_hash ORDER BY t.created_at DESC LIMIT 50 $$;

-- ---------- guest ----------
CREATE FUNCTION find_locality(p_text text) RETURNS TABLE(ward_id int, ward_no smallint, name text, name_hi text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT w.id, w.ward_no, l.name, l.name_hi FROM localities l JOIN wards w ON w.id=l.ward_id
   JOIN delimitations d ON d.id=w.delimitation_id
   WHERE d.valid_during @> today_ist() AND (similarity(l.name,p_text) > 0.25 OR l.name_hi = p_text)
   ORDER BY similarity(l.name,p_text) DESC, w.ward_no LIMIT 8 $$;
CREATE FUNCTION attach_guest_photo(p_key uuid, p_mobile_hash bytea, p_object text, p_mime text, p_size int, p_location geometry) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets;
BEGIN
  SELECT x.* INTO t FROM tickets x JOIN citizens c ON c.id=x.citizen_id
    WHERE x.idempotency_key=p_key AND c.mobile_hash=p_mobile_hash FOR UPDATE OF x;
  IF NOT FOUND OR t.created_at < now()-interval '10 minutes' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF EXISTS (SELECT FROM attachments WHERE object_key=p_object AND ticket_id=t.id) THEN RETURN; END IF;
  IF (SELECT count(*) FROM attachments WHERE ticket_id=t.id AND kind='COMPLAINT') >= 3 THEN RAISE EXCEPTION 'too many photos'; END IF;
  INSERT INTO attachments(ticket_id,kind,object_key,mime_type,size_bytes,location)
    VALUES (t.id,'COMPLAINT',p_object,p_mime,p_size,p_location);
END $$;
-- Safe timeline: no note, address or phone. Only the first letter of the worker's name.
CREATE FUNCTION track_details(p_code text) RETURNS TABLE(status ticket_status, ward_no smallint, category_en text, category_hi text,
  worker text, created_at timestamptz, events jsonb)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT t.status, w.ward_no, c.name_en, c.name_hi,
    (SELECT left(u.full_name,1)||'***' FROM users u WHERE u.id=t.worker_id), t.created_at,
    (SELECT coalesce(jsonb_agg(jsonb_build_object('kind',e.kind,'at',e.created_at) ORDER BY e.id),'[]') FROM ticket_events e
     WHERE e.ticket_id=t.id AND e.kind IN ('CREATED','ASSIGNED','STARTED','FINISHED','REASSIGNED','TRANSFERRED','REOPENED','APPROVED','AUTO_CLOSED','ADMIN_CLOSED','MERGED'))
  FROM tickets t JOIN wards w ON w.id=t.ward_id JOIN categories c ON c.id=t.category_id WHERE t.ticket_code=p_code
$$;
CREATE FUNCTION approval_view(p_token_hash bytea) RETURNS TABLE(ticket_code text, status ticket_status, category_en text, category_hi text,
  decision text, can_reopen boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT t.ticket_code, t.status, c.name_en, c.name_hi, a.decision,
    coalesce(a.decision='NO_RESPONSE' AND t.status='AUTO_CLOSED' AND t.closed_at > now()-interval '7 days'
      AND NOT EXISTS (SELECT FROM approval_requests r WHERE r.ticket_id=t.id AND r.created_at > a.created_at), false)
  FROM approval_requests a JOIN tickets t ON t.id=a.ticket_id JOIN categories c ON c.id=t.category_id WHERE a.token_hash=p_token_hash
$$;

-- ---------- worker ----------
-- Finishes the work and saves the citizen's alert together.
CREATE FUNCTION worker_submit(tid uuid, p_token_hash bytea, p_nonce text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE a uuid;
BEGIN
  PERFORM worker_finish(tid, p_token_hash);
  UPDATE approval_requests SET link_nonce=p_nonce WHERE ticket_id=tid AND decision IS NULL RETURNING id INTO a;
  INSERT INTO notifications(ticket_id,citizen_id,template,dedupe_key)
    SELECT t.id, t.citizen_id, 'APPROVAL_REQUEST', 'approve:'||a FROM tickets t WHERE t.id=tid;
END $$;

-- ---------- cleaning job ----------
CREATE FUNCTION clean_login_data() RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  DELETE FROM rate_limits WHERE window_start < now()-interval '1 day';
  DELETE FROM otp_challenges WHERE created_at < now()-interval '1 day';
  DELETE FROM refresh_sessions WHERE expires_at < now()-interval '1 day';
$$;
GRANT DELETE ON otp_challenges, refresh_sessions TO jnn_definer;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('rate_hit','auth_find','otp_create','otp_check','session_create','session_rotate','session_end','tickets_of_mobile',
      'find_locality','attach_guest_photo','track_details','approval_view','worker_submit','clean_login_data') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION rate_hit(text,int,int) TO jnn_auth, jnn_public;
GRANT EXECUTE ON FUNCTION auth_find(text), otp_create(bytea,text,bytea), otp_check(bytea,text,bytea), session_create(uuid,bytea),
  session_rotate(bytea,bytea), session_end(bytea), tickets_of_mobile(bytea) TO jnn_auth;
GRANT EXECUTE ON FUNCTION find_locality(text), attach_guest_photo(uuid,bytea,text,text,int,geometry), track_details(text), approval_view(bytea) TO jnn_public;
GRANT EXECUTE ON FUNCTION worker_submit(uuid,bytea,text) TO jnn_app;
GRANT EXECUTE ON FUNCTION clean_login_data() TO jnn_jobs;
