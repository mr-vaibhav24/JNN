-- What the owner actually said in each test recording (JNN-029, JNN-069), test site only.
-- People add words when they speak ("यार", "भैया", "और"). Counting against the written sentence
-- blames the ears for those. The owner types what they really said, and the comparison counts
-- against that. Recording the sentence again clears it, because the new words may differ.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

ALTER TABLE test_recordings ADD COLUMN said text
  CHECK (said IS NULL OR char_length(said) BETWEEN 1 AND 300);

DROP FUNCTION dev_test_recordings();
CREATE FUNCTION dev_test_recordings()
  RETURNS TABLE(number smallint, seconds numeric, recorded_at timestamptz, said text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN QUERY SELECT t.number, t.seconds, t.recorded_at, t.said FROM test_recordings t ORDER BY 1;
END $$;

-- p_number NULL: all of them (for the comparison).
DROP FUNCTION dev_test_sounds(int);
CREATE FUNCTION dev_test_sounds(p_number int)
  RETURNS TABLE(number smallint, sound bytea, said text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN QUERY SELECT t.number, t.sound, t.said FROM test_recordings t
    WHERE p_number IS NULL OR t.number = p_number ORDER BY 1;
END $$;

-- The same as in file 22, but a new recording clears what was said.
CREATE OR REPLACE FUNCTION set_test_recording(p_number int, p_sound bytea, p_seconds numeric)
  RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF p_sound IS NULL THEN
    DELETE FROM test_recordings WHERE number = p_number;
  ELSE
    INSERT INTO test_recordings(number, sound, seconds, recorded_by) VALUES (p_number, p_sound, p_seconds, ctx_user())
      ON CONFLICT (number) DO UPDATE SET sound = EXCLUDED.sound, seconds = EXCLUDED.seconds,
        recorded_by = EXCLUDED.recorded_by, recorded_at = now(), said = NULL;
  END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(), CASE WHEN p_sound IS NULL THEN 'DELETE' ELSE 'RECORD' END,
      'test_recording', p_number::text, jsonb_build_object('seconds', p_seconds));
END $$;

-- An empty text means "as written". False when that sentence has no recording.
CREATE FUNCTION set_test_said(p_number int, p_said text) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  UPDATE test_recordings SET said = NULLIF(btrim(p_said), '') WHERE number = p_number;
  IF NOT FOUND THEN RETURN false; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(), 'UPDATE', 'test_recording', p_number::text,
      jsonb_build_object('said', NULLIF(btrim(p_said), '') IS NOT NULL));
  RETURN true;
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('dev_test_recordings','dev_test_sounds','set_test_recording','set_test_said') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
    EXECUTE 'GRANT EXECUTE ON FUNCTION '||r.f||' TO jnn_app';
  END LOOP;
END $$;
