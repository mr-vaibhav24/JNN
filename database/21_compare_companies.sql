-- Comparing the outside companies with our own models (JNN-069), for the test site only.
-- A developer admin starts a comparison of every company that has a key, switched on or not.
-- The server gets the encrypted keys to pass to Neha's service; the keys are never shown, and
-- the activity list says only that a comparison was started.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

CREATE FUNCTION dev_compare_companies()
  RETURNS TABLE(part text, company text, key_enc bytea, model text, speaker text)
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(), 'COMPARE', 'voice_company', 'all',
      jsonb_build_object('companies', (SELECT count(*) FROM voice_companies v WHERE v.key_enc IS NOT NULL)));
  RETURN QUERY SELECT v.part, v.company, v.key_enc, v.model, v.speaker
    FROM voice_companies v WHERE v.key_enc IS NOT NULL ORDER BY v.part, v.company;
END $$;

ALTER FUNCTION dev_compare_companies() OWNER TO jnn_definer;
REVOKE ALL ON FUNCTION dev_compare_companies() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION dev_compare_companies() TO jnn_app;
