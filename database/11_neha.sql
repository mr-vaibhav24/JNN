-- Calls with Neha (JNN-028, 030, 034) and corrected transcripts for training (JNN-035).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

ALTER TABLE ai_calls ADD COLUMN ended_at timestamptz;
CREATE INDEX ON ai_calls (ticket_id);

CREATE FUNCTION call_start(p_recording boolean, p_training boolean) RETURNS uuid
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  -- Training needs a saved transcript, so it also needs the first consent.
  INSERT INTO ai_calls(direction,channel,recording_consent,training_consent)
    VALUES ('INBOUND','WEBRTC',p_recording,p_recording AND p_training) RETURNING id $$;

-- Saved once. The words are kept only with consent, and only if a complaint was filed in this call:
-- otherwise nobody could find them later to delete them.
CREATE FUNCTION call_finish(p_call uuid, p_ticket_code text, p_transcript text, p_seconds int) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c ai_calls; t tickets;
BEGIN
  SELECT * INTO c FROM ai_calls WHERE id=p_call AND ended_at IS NULL AND created_at > now()-interval '2 hours' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'wrong status'; END IF;
  -- FOR SHARE: the details cannot be deleted at the same moment.
  SELECT * INTO t FROM tickets WHERE ticket_code=p_ticket_code AND idempotency_key=c.id AND source='VOICE_AI_WEB' AND erased_at IS NULL FOR SHARE;
  UPDATE ai_calls SET ended_at=now(), duration_sec=least(greatest(p_seconds,0),7200), ticket_id=t.id, ward_id=t.ward_id,
    transcript=CASE WHEN c.recording_consent AND t.id IS NOT NULL THEN left(p_transcript,40000) END WHERE id=c.id;
END $$;

CREATE TABLE call_reviews (
  call_id uuid PRIMARY KEY REFERENCES ai_calls, transcript text NOT NULL CHECK (length(transcript) BETWEEN 1 AND 40000),
  usable boolean NOT NULL, reviewed_by uuid NOT NULL REFERENCES users, reviewed_at timestamptz NOT NULL DEFAULT now());
ALTER TABLE call_reviews OWNER TO jnn_owner;
ALTER TABLE call_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_reviews FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON call_reviews TO jnn_definer;
GRANT SELECT ON call_reviews TO jnn_app;
CREATE POLICY p ON call_reviews FOR SELECT TO jnn_app USING (ctx_role()='DEV_ADMIN');

CREATE FUNCTION lab_review(p_call uuid, p_transcript text, p_usable boolean) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  PERFORM FROM ai_calls WHERE id=p_call AND training_consent AND transcript IS NOT NULL FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'wrong status'; END IF;
  INSERT INTO call_reviews(call_id,transcript,usable,reviewed_by) VALUES (p_call,p_transcript,p_usable,ctx_user())
    ON CONFLICT (call_id) DO UPDATE SET transcript=EXCLUDED.transcript, usable=EXCLUDED.usable, reviewed_by=EXCLUDED.reviewed_by, reviewed_at=now();
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'CALL_REVIEWED','call',p_call::text);
END $$;

-- When the words of a call are deleted, their corrected copy goes too.
CREATE FUNCTION _clear_call_review() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  DELETE FROM call_reviews WHERE call_id=NEW.id;
  RETURN NULL;
END $$;
CREATE TRIGGER clear_call_review AFTER UPDATE OF transcript ON ai_calls FOR EACH ROW
  WHEN (NEW.transcript IS NULL AND OLD.transcript IS NOT NULL) EXECUTE FUNCTION _clear_call_review();

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('call_start','call_finish','lab_review','_clear_call_review') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION call_start(boolean,boolean), call_finish(uuid,text,text,int) TO jnn_public;
GRANT EXECUTE ON FUNCTION lab_review(uuid,text,boolean) TO jnn_app;
