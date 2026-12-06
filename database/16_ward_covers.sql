-- Cover pictures of a ward's own page (/W144), chosen by its Parshad. Up to 4.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- Old pictures are deleted when they are changed or the term ends, like the photo.
CREATE OR REPLACE FUNCTION _parshad_photo() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT upper_inf(NEW.during) THEN NEW.profile := NEW.profile - 'photo' - 'covers'; END IF;
  IF OLD.profile ? 'photo' AND NEW.profile->>'photo' IS DISTINCT FROM OLD.profile->>'photo' THEN
    INSERT INTO files_to_delete(object_key) VALUES (OLD.profile->>'photo') ON CONFLICT DO NOTHING;
  END IF;
  INSERT INTO files_to_delete(object_key)
    SELECT k FROM jsonb_array_elements_text(coalesce(OLD.profile->'covers','[]')) k
    WHERE NOT coalesce(NEW.profile->'covers','[]') ? k ON CONFLICT DO NOTHING;
  RETURN NEW;
END $$;

CREATE FUNCTION set_parshad_covers(p_keys text[]) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'PARSHAD' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF p_keys IS NULL OR cardinality(p_keys) > 4
    OR EXISTS (SELECT FROM unnest(p_keys) k WHERE k IS NULL OR k !~ '^parshads/[0-9a-f]{64}\.jpg$')
    OR cardinality(p_keys) <> (SELECT count(DISTINCT k) FROM unnest(p_keys) k) THEN
    RAISE EXCEPTION 'wrong status';
  END IF;
  UPDATE parshad_terms SET profile = profile || jsonb_build_object('covers', to_jsonb(p_keys))
    WHERE user_id=ctx_user() AND during @> today_ist();
  IF NOT FOUND THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'COVERS_SET','user',ctx_user()::text);
END $$;

-- The pictures the ward page shows now, in the Parshad's order. Empty without a Parshad.
CREATE FUNCTION parshad_covers(p_ward_no int) RETURNS text[]
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT coalesce((
    SELECT ARRAY(SELECT x.k FROM jsonb_array_elements_text(coalesce(t.profile->'covers','[]')) WITH ORDINALITY AS x(k, n) ORDER BY x.n)
    FROM parshad_terms t JOIN users u ON u.id=t.user_id AND u.is_active
    JOIN wards w ON w.id=t.ward_id JOIN delimitations d ON d.id=w.delimitation_id
    WHERE w.ward_no=p_ward_no AND t.during @> today_ist() AND d.valid_during @> today_ist()), '{}') $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('_parshad_photo','set_parshad_covers','parshad_covers') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION parshad_covers(int) TO jnn_public;
GRANT EXECUTE ON FUNCTION set_parshad_covers(text[]), parshad_covers(int) TO jnn_app;
