-- The owner's own voice saying the 10 made-up test sentences (JNN-029, JNN-069), test site only.
-- A developer admin records each sentence once on /dev/companies. They are used to count the
-- words our ears hear wrongly in a real voice, and in the comparison of voice companies (the
-- companies compared get the sound). No caller's voice is ever kept here. Each can be removed.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

CREATE TABLE test_recordings (
  number smallint PRIMARY KEY CHECK (number BETWEEN 1 AND 10),
  sound bytea NOT NULL CHECK (octet_length(sound) BETWEEN 3200 AND 640000),  -- 16 kHz, 0.1 to 20 s
  seconds numeric(4,1) NOT NULL CHECK (seconds > 0 AND seconds <= 20),
  recorded_by uuid REFERENCES users, recorded_at timestamptz NOT NULL DEFAULT now());
ALTER TABLE test_recordings OWNER TO jnn_owner;
ALTER TABLE test_recordings ENABLE ROW LEVEL SECURITY;
ALTER TABLE test_recordings FORCE ROW LEVEL SECURITY;  -- only through the functions below
GRANT SELECT, INSERT, UPDATE, DELETE ON test_recordings TO jnn_definer;

CREATE FUNCTION dev_test_recordings()
  RETURNS TABLE(number smallint, seconds numeric, recorded_at timestamptz)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN QUERY SELECT t.number, t.seconds, t.recorded_at FROM test_recordings t ORDER BY 1;
END $$;

-- p_number NULL: all of them (for the comparison).
CREATE FUNCTION dev_test_sounds(p_number int)
  RETURNS TABLE(number smallint, sound bytea)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN QUERY SELECT t.number, t.sound FROM test_recordings t
    WHERE p_number IS NULL OR t.number = p_number ORDER BY 1;
END $$;

-- p_sound NULL removes the recording.
CREATE FUNCTION set_test_recording(p_number int, p_sound bytea, p_seconds numeric) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF p_sound IS NULL THEN
    DELETE FROM test_recordings WHERE number = p_number;
  ELSE
    INSERT INTO test_recordings(number, sound, seconds, recorded_by) VALUES (p_number, p_sound, p_seconds, ctx_user())
      ON CONFLICT (number) DO UPDATE SET sound = EXCLUDED.sound, seconds = EXCLUDED.seconds,
        recorded_by = EXCLUDED.recorded_by, recorded_at = now();
  END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(), CASE WHEN p_sound IS NULL THEN 'DELETE' ELSE 'RECORD' END,
      'test_recording', p_number::text, jsonb_build_object('seconds', p_seconds));
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('dev_test_recordings','dev_test_sounds','set_test_recording') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
    EXECUTE 'GRANT EXECUTE ON FUNCTION '||r.f||' TO jnn_app';
  END LOOP;
END $$;
