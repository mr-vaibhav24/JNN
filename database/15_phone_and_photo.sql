-- Telephone calls with Neha, sound recordings (JNN-032, 034), and the photo of a Parshad (JNN-019).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- ---------- calls from the website or the telephone ----------
DROP FUNCTION call_start(boolean,boolean);
CREATE FUNCTION call_start(p_recording boolean, p_training boolean, p_channel text) RETURNS uuid
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  -- Training needs a saved transcript, so it also needs the first consent.
  INSERT INTO ai_calls(direction,channel,recording_consent,training_consent)
    VALUES ('INBOUND',p_channel,p_recording,p_recording AND p_training) RETURNING id $$;

CREATE OR REPLACE FUNCTION call_finish(p_call uuid, p_ticket_code text, p_transcript text, p_seconds int) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c ai_calls; t tickets;
BEGIN
  SELECT * INTO c FROM ai_calls WHERE id=p_call AND ended_at IS NULL AND created_at > now()-interval '2 hours' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'wrong status'; END IF;
  -- FOR SHARE: the details cannot be deleted at the same moment.
  SELECT * INTO t FROM tickets WHERE ticket_code=p_ticket_code AND idempotency_key=c.id AND erased_at IS NULL
    AND source=CASE c.channel WHEN 'PSTN' THEN 'VOICE_AI_PSTN' ELSE 'VOICE_AI_WEB' END::ticket_source FOR SHARE;
  UPDATE ai_calls SET ended_at=now(), duration_sec=least(greatest(p_seconds,0),7200), ticket_id=t.id, ward_id=t.ward_id,
    transcript=CASE WHEN c.recording_consent AND t.id IS NOT NULL THEN left(p_transcript,40000) END WHERE id=c.id;
END $$;

-- May the sound of this call be kept? Only with consent, with a complaint, once, and just after the call.
CREATE FUNCTION call_sound(p_call uuid, p_key text) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c ai_calls;
BEGIN
  IF p_key !~ '^calls/[0-9a-f]{64}\.ogg$' THEN RAISE EXCEPTION 'wrong status'; END IF;
  SELECT * INTO c FROM ai_calls WHERE id=p_call AND recording_consent AND ticket_id IS NOT NULL AND audio_key IS NULL
    AND transcript IS NOT NULL AND ended_at > now()-interval '15 minutes' FOR UPDATE;
  IF NOT FOUND THEN RETURN false; END IF;
  PERFORM FROM tickets WHERE id=c.ticket_id AND erased_at IS NULL FOR SHARE;
  IF NOT FOUND THEN RETURN false; END IF;
  UPDATE ai_calls SET audio_key=p_key WHERE id=c.id;
  RETURN true;
END $$;

-- ---------- photo of the Parshad ----------
-- Shown to everyone on the ward page. The old file is deleted when it is changed or the term ends.
CREATE FUNCTION _parshad_photo() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT upper_inf(NEW.during) THEN NEW.profile := NEW.profile - 'photo'; END IF;
  IF OLD.profile ? 'photo' AND NEW.profile->>'photo' IS DISTINCT FROM OLD.profile->>'photo' THEN
    INSERT INTO files_to_delete(object_key) VALUES (OLD.profile->>'photo') ON CONFLICT DO NOTHING;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER parshad_photo BEFORE UPDATE ON parshad_terms FOR EACH ROW EXECUTE FUNCTION _parshad_photo();

CREATE FUNCTION set_parshad_photo(p_key text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'PARSHAD' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF p_key IS NOT NULL AND p_key !~ '^parshads/[0-9a-f]{64}\.jpg$' THEN RAISE EXCEPTION 'wrong status'; END IF;
  UPDATE parshad_terms SET profile=CASE WHEN p_key IS NULL THEN profile - 'photo' ELSE profile || jsonb_build_object('photo',p_key) END
    WHERE user_id=ctx_user() AND during @> today_ist();
  IF NOT FOUND THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id)
    VALUES (ctx_user(),CASE WHEN p_key IS NULL THEN 'PHOTO_REMOVED' ELSE 'PHOTO_SET' END,'user',ctx_user()::text);
END $$;
CREATE FUNCTION parshad_photo(p_ward_no int) RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT t.profile->>'photo' FROM parshad_terms t JOIN users u ON u.id=t.user_id AND u.is_active
  JOIN wards w ON w.id=t.ward_id JOIN delimitations d ON d.id=w.delimitation_id
  WHERE w.ward_no=p_ward_no AND t.during @> today_ist() AND d.valid_during @> today_ist() $$;

-- ---------- map of all wards ----------
-- Borders are made simpler: only for drawing, never for finding the ward of a complaint.
CREATE FUNCTION ward_map() RETURNS TABLE(ward_no smallint, zone_id smallint, name text, name_hi text, source text, border text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT w.ward_no, w.zone_id, w.name, w.name_hi, w.boundary_source, ST_AsGeoJSON(ST_SimplifyPreserveTopology(w.boundary, 0.0001), 5)
  FROM wards w JOIN delimitations d ON d.id=w.delimitation_id
  WHERE d.valid_during @> today_ist() AND w.boundary IS NOT NULL ORDER BY w.ward_no $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('call_start','call_finish','call_sound','_parshad_photo','set_parshad_photo','parshad_photo','ward_map') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION call_start(boolean,boolean,text), call_finish(uuid,text,text,int), call_sound(uuid,text),
  parshad_photo(int), ward_map() TO jnn_public;
GRANT EXECUTE ON FUNCTION set_parshad_photo(text), parshad_photo(int), ward_map() TO jnn_app;
