-- Consent, deletion and keep-times (JNN-040).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

ALTER TABLE tickets ADD COLUMN erased_at timestamptz;             -- personal details were removed
ALTER TABLE erasure_requests ADD COLUMN cancel_open boolean NOT NULL DEFAULT false;  -- do not wait for open complaints
ALTER TABLE erasure_requests ADD COLUMN marked_at timestamptz;    -- saved outside the database, for use after a restore
CREATE UNIQUE INDEX one_open_erasure ON erasure_requests (citizen_id) WHERE state = 'REQUESTED';
ALTER TABLE retention_policies ADD CONSTRAINT known_type CHECK
  (data_type IN ('CLOSED_TICKETS','DIRECTORY','CALLS','NOTIFICATIONS'));
ALTER TABLE retention_policies ADD CONSTRAINT not_too_short CHECK (keep_days >= 30);  -- a typing mistake must not delete everything

CREATE TABLE files_to_delete (            -- photos and recordings waiting to be deleted from storage
  object_key text PRIMARY KEY, tries int NOT NULL DEFAULT 0);
ALTER TABLE files_to_delete OWNER TO jnn_owner;
ALTER TABLE files_to_delete ENABLE ROW LEVEL SECURITY;
ALTER TABLE files_to_delete FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON files_to_delete TO jnn_definer;
GRANT DELETE ON attachments, directory_entries, survey_responses, notifications TO jnn_definer;
-- History stays. Only its free text can be removed, because it may name a person.
GRANT UPDATE (note) ON ticket_events TO jnn_definer;

-- A late photo must not be added after the details were removed.
CREATE FUNCTION _no_photo_after_erase() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE e timestamptz;
BEGIN
  SELECT erased_at INTO e FROM tickets WHERE id=NEW.ticket_id FOR SHARE;
  IF e IS NOT NULL THEN RAISE EXCEPTION 'wrong status'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER no_photo_after_erase BEFORE INSERT ON attachments FOR EACH ROW EXECUTE FUNCTION _no_photo_after_erase();

CREATE FUNCTION _random_hash() RETURNS bytea LANGUAGE sql VOLATILE SET search_path = pg_catalog AS
$$ SELECT decode(replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''), 'hex') $$;

-- Keeps the ticket number, ward, category, status and dates, for honest totals. Removes the rest.
CREATE FUNCTION _erase_ticket(tid uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  INSERT INTO files_to_delete(object_key)
    SELECT object_key FROM attachments WHERE ticket_id=tid
    UNION SELECT audio_key FROM ai_calls WHERE ticket_id=tid AND audio_key IS NOT NULL ON CONFLICT DO NOTHING;
  DELETE FROM attachments WHERE ticket_id=tid;
  UPDATE ai_calls SET audio_key=NULL, transcript=NULL, extracted=NULL WHERE ticket_id=tid;
  UPDATE ticket_events SET note=NULL WHERE ticket_id=tid AND note IS NOT NULL;
  UPDATE ticket_transfers SET reason='[removed]' WHERE ticket_id=tid;
  UPDATE approval_requests SET feedback=NULL, link_nonce=NULL, token_hash=_random_hash() WHERE ticket_id=tid;  -- old links stop working
  UPDATE tickets SET description='[removed]', address='[removed]', colony=NULL, landmark=NULL, location=NULL,
    erased_at=now(), updated_at=now() WHERE id=tid;
END $$;

CREATE FUNCTION _erase_citizen(cid uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE h bytea;
BEGIN
  SELECT mobile_hash INTO h FROM citizens WHERE id=cid;
  DELETE FROM otp_challenges WHERE mobile_hash=h;
  DELETE FROM directory_entries WHERE citizen_id=cid;
  DELETE FROM survey_responses WHERE citizen_id=cid;
  UPDATE notifications SET skipped_at=now() WHERE citizen_id=cid AND sent_at IS NULL AND failed_at IS NULL AND skipped_at IS NULL;
  UPDATE consents SET withdrawn_at=now() WHERE citizen_id=cid AND withdrawn_at IS NULL;  -- proof only: no personal details inside
  -- The old number no longer leads here. A new complaint from it makes a new person.
  UPDATE citizens SET full_name='[removed]', mobile_enc='', mobile_hash=_random_hash(), erased_at=now() WHERE id=cid;
END $$;

-- ---------- the citizen, after a correct code ----------
CREATE FUNCTION privacy_leave_directory(p_mobile_hash bytea) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c uuid;
BEGIN
  SELECT id INTO c FROM citizens WHERE mobile_hash=p_mobile_hash FOR UPDATE;
  IF NOT FOUND THEN RETURN false; END IF;
  DELETE FROM directory_entries WHERE citizen_id=c;
  UPDATE consents SET withdrawn_at=now() WHERE citizen_id=c AND purpose='DIRECTORY' AND withdrawn_at IS NULL;
  RETURN true;
END $$;
-- The details go within minutes, or when the last open complaint closes.
CREATE FUNCTION privacy_ask_erase(p_mobile_hash bytea, p_cancel_open boolean) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c uuid;
BEGIN
  IF p_cancel_open IS NULL THEN RAISE EXCEPTION 'decision needed'; END IF;
  SELECT id INTO c FROM citizens WHERE mobile_hash=p_mobile_hash FOR UPDATE;
  IF NOT FOUND THEN RETURN false; END IF;
  -- Directory permission ends at once, even if a complaint is still open.
  PERFORM privacy_leave_directory(p_mobile_hash);
  INSERT INTO erasure_requests(citizen_id,cancel_open) VALUES (c,p_cancel_open)
    ON CONFLICT (citizen_id) WHERE state='REQUESTED' DO UPDATE SET cancel_open=erasure_requests.cancel_open OR EXCLUDED.cancel_open;
  RETURN true;
END $$;

-- ---------- background job ----------
CREATE FUNCTION erasures_due() RETURNS SETOF uuid LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT r.id FROM erasure_requests r WHERE r.state='REQUESTED'
    AND (r.cancel_open OR NOT EXISTS (SELECT FROM tickets t WHERE t.citizen_id=r.citizen_id AND t.closed_at IS NULL))
    ORDER BY r.requested_at LIMIT 200 $$;
-- True = done. False = wait, and look again at the next run.
CREATE FUNCTION erase_one(p_request uuid) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE r erasure_requests; t tickets; known int;
BEGIN
  SELECT * INTO r FROM erasure_requests WHERE id=p_request AND state='REQUESTED' FOR UPDATE SKIP LOCKED;
  IF NOT FOUND THEN RETURN false; END IF;
  PERFORM 1 FROM tickets WHERE citizen_id=r.citizen_id ORDER BY id FOR NO KEY UPDATE;
  GET DIAGNOSTICS known = ROW_COUNT;
  PERFORM 1 FROM citizens WHERE id=r.citizen_id FOR UPDATE;
  -- A complaint may have arrived at this same moment.
  IF (SELECT count(*) FROM tickets WHERE citizen_id=r.citizen_id) <> known THEN RETURN false; END IF;
  IF EXISTS (SELECT FROM tickets x WHERE x.citizen_id=r.citizen_id AND x.closed_at IS NULL AND (NOT r.cancel_open
      -- Other people's complaints were joined to this one, so their problem must be solved first.
      OR EXISTS (SELECT FROM tickets d WHERE d.duplicate_of=x.id AND d.citizen_id<>r.citizen_id))) THEN RETURN false; END IF;
  FOR t IN SELECT * FROM tickets WHERE citizen_id=r.citizen_id LOOP
    IF t.closed_at IS NULL THEN
      UPDATE approval_requests SET decision='CANCELLED', decided_at=clock_timestamp() WHERE ticket_id=t.id AND decision IS NULL;
      UPDATE ticket_transfers SET state='REJECTED' WHERE ticket_id=t.id AND state='REQUESTED';
      UPDATE tickets SET status='CLOSED', closed_at=now(), needs_worker=false WHERE id=t.id;
      PERFORM _log(t.id,'CITIZEN_WITHDREW',t.status,'CLOSED','CITIZEN',NULL);
      IF t.worker_id IS NOT NULL THEN
        INSERT INTO notifications(ticket_id,user_id,template,dedupe_key) VALUES (t.id,t.worker_id,'TASK_CANCELLED','cancel:'||t.id) ON CONFLICT DO NOTHING;
      END IF;
    END IF;
    IF t.erased_at IS NULL THEN PERFORM _erase_ticket(t.id); END IF;
  END LOOP;
  PERFORM _erase_citizen(r.citizen_id);
  UPDATE erasure_requests SET state='DONE', completed_at=now() WHERE id=r.id;
  INSERT INTO audit_log(action,target_type,target_id) VALUES ('ERASED','citizen',r.citizen_id::text);
  RETURN true;
END $$;
-- A random id is saved in the file storage, so a restored old backup can be cleaned again.
CREATE FUNCTION erasures_to_mark() RETURNS SETOF uuid LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT DISTINCT citizen_id FROM erasure_requests WHERE state='DONE' AND marked_at IS NULL LIMIT 200 $$;
CREATE FUNCTION erasure_marked(p_citizen uuid) RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ UPDATE erasure_requests SET marked_at=now() WHERE citizen_id=p_citizen AND state='DONE' AND marked_at IS NULL $$;
CREATE FUNCTION erase_again(p_citizen uuid) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT EXISTS (SELECT FROM citizens WHERE id=p_citizen AND erased_at IS NULL) THEN RETURN false; END IF;
  INSERT INTO erasure_requests(citizen_id,cancel_open,reason) VALUES (p_citizen,true,'restored from backup')
    ON CONFLICT (citizen_id) WHERE state='REQUESTED' DO UPDATE SET cancel_open=true;
  RETURN true;
END $$;

-- A file that fails goes to the back of the line.
CREATE FUNCTION files_due() RETURNS SETOF text LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  WITH x AS (UPDATE files_to_delete SET tries=tries+1 WHERE object_key IN
    (SELECT object_key FROM files_to_delete ORDER BY tries, object_key LIMIT 200) RETURNING object_key)
  SELECT object_key FROM x $$;
CREATE FUNCTION file_deleted(p_key text) RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ DELETE FROM files_to_delete WHERE object_key=p_key $$;
-- Numbers only, for monitoring.
CREATE FUNCTION privacy_status() RETURNS TABLE(requests bigint, oldest_days int, files bigint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT count(*), coalesce(extract(day FROM now()-min(requested_at)),0)::int, (SELECT count(*) FROM files_to_delete)
  FROM erasure_requests WHERE state='REQUESTED' $$;

-- ---------- keep-times ----------
-- Nothing is cleared until a Nagar Nigam admin sets a keep-time.
CREATE FUNCTION set_retention(p_type text, p_days int) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'NIGAM_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO retention_policies(data_type,keep_days,approved_by) VALUES (p_type,p_days,ctx_user()::text)
    ON CONFLICT (data_type) DO UPDATE SET keep_days=EXCLUDED.keep_days, approved_by=EXCLUDED.approved_by;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(),'RETENTION_SET','data_type',p_type,jsonb_build_object('days',p_days));
END $$;
CREATE FUNCTION get_retention() RETURNS TABLE(data_type text, keep_days int) LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT r.data_type, r.keep_days FROM retention_policies r WHERE ctx_admin() ORDER BY 1 $$;

-- Runs every night. Clears up to 500 tickets and 500 people; the next night continues.
CREATE FUNCTION run_retention() RETURNS int LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE r record; p retention_policies; n int := 0; k int; cut timestamptz;
BEGIN
  FOR p IN SELECT * FROM retention_policies WHERE approved_by IS NOT NULL ORDER BY data_type LOOP
    cut := now() - make_interval(days => p.keep_days);
    IF p.data_type='CALLS' THEN
      INSERT INTO files_to_delete(object_key) SELECT audio_key FROM ai_calls WHERE audio_key IS NOT NULL AND created_at<cut ON CONFLICT DO NOTHING;
      UPDATE ai_calls SET audio_key=NULL, transcript=NULL, extracted=NULL
        WHERE created_at<cut AND num_nonnulls(audio_key,transcript,extracted)>0;
      GET DIAGNOSTICS k = ROW_COUNT; n := n+k;
    ELSIF p.data_type='DIRECTORY' THEN
      WITH gone AS (DELETE FROM directory_entries WHERE coalesce(last_contacted_at,created_at)<cut RETURNING citizen_id)
      UPDATE consents c SET withdrawn_at=now() WHERE c.purpose='DIRECTORY' AND c.withdrawn_at IS NULL AND c.citizen_id IN (SELECT citizen_id FROM gone)
        AND NOT EXISTS (SELECT FROM directory_entries d WHERE d.citizen_id=c.citizen_id AND coalesce(d.last_contacted_at,d.created_at)>=cut);
      GET DIAGNOSTICS k = ROW_COUNT; n := n+k;
    ELSIF p.data_type='NOTIFICATIONS' THEN
      DELETE FROM notifications WHERE send_after<cut AND num_nonnulls(sent_at,failed_at,skipped_at)>0;
      GET DIAGNOSTICS k = ROW_COUNT; n := n+k;
    ELSIF p.data_type='CLOSED_TICKETS' THEN
      FOR r IN SELECT id, citizen_id FROM tickets WHERE closed_at<cut AND erased_at IS NULL
        ORDER BY id LIMIT 500 FOR NO KEY UPDATE SKIP LOCKED LOOP
        PERFORM _erase_ticket(r.id); n := n+1;
      END LOOP;
      -- A person with nothing left here is removed too.
      FOR r IN SELECT c.id FROM citizens c WHERE c.erased_at IS NULL AND c.created_at<cut
          AND NOT EXISTS (SELECT FROM tickets t WHERE t.citizen_id=c.id AND t.erased_at IS NULL)
          AND NOT EXISTS (SELECT FROM directory_entries d WHERE d.citizen_id=c.id)
        ORDER BY c.id LIMIT 500 FOR UPDATE SKIP LOCKED LOOP
        -- Look again now that the row is locked: a new complaint may have just arrived.
        CONTINUE WHEN EXISTS (SELECT FROM tickets t WHERE t.citizen_id=r.id AND t.erased_at IS NULL);
        PERFORM _erase_citizen(r.id); n := n+1;
        UPDATE erasure_requests SET state='DONE', completed_at=now() WHERE citizen_id=r.id AND state='REQUESTED';
      END LOOP;
    END IF;
  END LOOP;
  RETURN n;
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('_no_photo_after_erase','_random_hash','_erase_ticket','_erase_citizen','privacy_leave_directory','privacy_ask_erase',
      'erasures_due','erase_one','erasures_to_mark','erasure_marked','erase_again','files_due','file_deleted','privacy_status',
      'set_retention','get_retention','run_retention') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION privacy_leave_directory(bytea), privacy_ask_erase(bytea,boolean) TO jnn_auth;
GRANT EXECUTE ON FUNCTION erasures_due(), erase_one(uuid), erasures_to_mark(), erasure_marked(uuid), erase_again(uuid),
  files_due(), file_deleted(text), privacy_status(), run_retention() TO jnn_jobs;
GRANT EXECUTE ON FUNCTION set_retention(text,int), get_retention() TO jnn_app;
