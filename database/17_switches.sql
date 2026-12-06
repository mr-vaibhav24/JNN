-- Switches a developer admin can turn on and off, like Neha. Everyone may read them.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

CREATE TABLE switches (
  name text PRIMARY KEY CHECK (name ~ '^[a-z_]{2,40}$'), is_on boolean NOT NULL,
  changed_by uuid REFERENCES users, changed_at timestamptz NOT NULL DEFAULT now());
INSERT INTO switches(name, is_on) VALUES ('neha', true);
ALTER TABLE switches OWNER TO jnn_owner;
ALTER TABLE switches ENABLE ROW LEVEL SECURITY;
ALTER TABLE switches FORCE ROW LEVEL SECURITY;  -- only through the functions below
GRANT SELECT, UPDATE ON switches TO jnn_definer;

CREATE FUNCTION public_switches() RETURNS TABLE(name text, is_on boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT s.name, s.is_on FROM switches s ORDER BY s.name $$;

CREATE FUNCTION set_switch(p_name text, p_on boolean) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'DEV_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  UPDATE switches SET is_on=p_on, changed_by=ctx_user(), changed_at=now() WHERE name=p_name AND is_on IS DISTINCT FROM p_on;
  IF NOT FOUND THEN
    IF NOT EXISTS (SELECT FROM switches WHERE name=p_name) THEN RAISE EXCEPTION 'wrong status'; END IF;
    RETURN;  -- already so
  END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id)
    VALUES (ctx_user(),CASE WHEN p_on THEN 'SWITCH_ON' ELSE 'SWITCH_OFF' END,'switch',p_name);
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('public_switches','set_switch') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION public_switches() TO jnn_public, jnn_app;
GRANT EXECUTE ON FUNCTION set_switch(text,boolean) TO jnn_app;
