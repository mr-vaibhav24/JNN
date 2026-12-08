-- Outside companies for Neha's brain, ears or voice (JNN-069), for the test site only.
-- The owner's choice (8 December 2026): Sarvam AI and Groq, only with made-up callers, until the
-- Nagar Nigam agrees. The server refuses them on the live site. A developer admin puts in the
-- company's key and switches it on; at most one company per part is on. The key is encrypted
-- by the server and is never shown again, not even to the developer admin.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

CREATE TABLE voice_companies (
  part text NOT NULL CHECK (part IN ('brain','ears','voice')),
  company text NOT NULL CHECK (company IN ('sarvam','groq')),
  key_enc bytea,
  model text NOT NULL DEFAULT '' CHECK (model ~ '^[A-Za-z0-9._:/-]{0,80}$'),
  speaker text NOT NULL DEFAULT '' CHECK (speaker ~ '^[A-Za-z0-9_-]{0,60}$'),
  is_on boolean NOT NULL DEFAULT false,
  changed_by uuid REFERENCES users, changed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (part, company),
  CONSTRAINT groq_thinks_only CHECK (company <> 'groq' OR part = 'brain'),
  CONSTRAINT on_needs_key CHECK (NOT is_on OR key_enc IS NOT NULL));
CREATE UNIQUE INDEX one_company_per_part ON voice_companies(part) WHERE is_on;
INSERT INTO voice_companies(part, company, model, speaker) VALUES
  ('brain','sarvam','sarvam-105b-conversations',''),
  ('ears','sarvam','saaras:v4',''),
  ('voice','sarvam','bulbul:v3','priya'),
  ('brain','groq','llama-3.3-70b-versatile','');
ALTER TABLE voice_companies OWNER TO jnn_owner;
ALTER TABLE voice_companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE voice_companies FORCE ROW LEVEL SECURITY;  -- only through the functions below
GRANT SELECT, UPDATE ON voice_companies TO jnn_definer;

-- What the panel shows: never the key, only whether there is one.
CREATE FUNCTION dev_voice_companies()
  RETURNS TABLE(part text, company text, has_key boolean, model text, speaker text, is_on boolean, changed_at timestamptz)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN QUERY SELECT v.part, v.company, v.key_enc IS NOT NULL, v.model, v.speaker, v.is_on, v.changed_at
    FROM voice_companies v ORDER BY v.part, v.company;
END $$;

-- p_key NULL keeps the saved key; p_forget removes it (and switches the company off).
CREATE FUNCTION set_voice_company(p_part text, p_company text, p_key bytea, p_forget boolean,
  p_model text, p_speaker text, p_on boolean) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF NOT EXISTS (SELECT FROM voice_companies WHERE part=p_part AND company=p_company) THEN
    RAISE EXCEPTION 'wrong status';
  END IF;
  IF p_on THEN  -- the other company for the same part goes off
    UPDATE voice_companies SET is_on=false, changed_by=ctx_user(), changed_at=now()
      WHERE part=p_part AND company<>p_company AND is_on;
  END IF;
  UPDATE voice_companies SET
      key_enc = CASE WHEN p_forget THEN NULL ELSE coalesce(p_key, key_enc) END,
      model = p_model, speaker = p_speaker, is_on = p_on AND NOT p_forget,
      changed_by = ctx_user(), changed_at = now()
    WHERE part=p_part AND company=p_company;
  -- The key itself is never written to the log.
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(), CASE WHEN p_on AND NOT p_forget THEN 'SWITCH_ON' ELSE 'SWITCH_OFF' END,
      'voice_company', p_part||':'||p_company,
      jsonb_build_object('model',p_model,'speaker',p_speaker,'new_key',p_key IS NOT NULL,'key_removed',p_forget));
END $$;

-- For Neha's service only (through the server's internal address): the companies switched on.
CREATE FUNCTION neha_voice_companies()
  RETURNS TABLE(part text, company text, key_enc bytea, model text, speaker text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT v.part, v.company, v.key_enc, v.model, v.speaker FROM voice_companies v WHERE v.is_on ORDER BY 1 $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('dev_voice_companies','set_voice_company','neha_voice_companies') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION dev_voice_companies(), set_voice_company(text,text,bytea,boolean,text,text,boolean) TO jnn_app;
GRANT EXECUTE ON FUNCTION neha_voice_companies() TO jnn_public;
