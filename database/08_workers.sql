-- Worker team management (JNN-017).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- A Parshad always gets their own ward. An admin must name a current ward. Nobody else is allowed.
CREATE FUNCTION _managed_ward(p_ward int) RETURNS int LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE w int;
BEGIN
  IF ctx_role()='PARSHAD' THEN
    w := ctx_ward();
    IF p_ward IS NOT NULL AND p_ward IS DISTINCT FROM w THEN RAISE EXCEPTION 'not allowed'; END IF;
  ELSIF ctx_admin() THEN
    SELECT x.id INTO w FROM wards x JOIN delimitations d ON d.id=x.delimitation_id WHERE x.id=p_ward AND d.valid_during @> today_ist();
    IF w IS NULL THEN RAISE EXCEPTION 'ward is not current'; END IF;
  END IF;
  IF w IS NULL THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN w;
END $$;

CREATE FUNCTION _set_skills(p_worker uuid, p_skills int[]) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF EXISTS (SELECT FROM unnest(p_skills) s WHERE NOT EXISTS (SELECT FROM categories c WHERE c.id=s AND c.level=1 AND c.is_active))
    THEN RAISE EXCEPTION 'bad category'; END IF;
  DELETE FROM worker_skills WHERE user_id=p_worker AND NOT category_id = ANY(p_skills);
  INSERT INTO worker_skills(user_id,category_id) SELECT DISTINCT p_worker, s FROM unnest(p_skills) s ON CONFLICT DO NOTHING;
END $$;
GRANT DELETE ON worker_skills TO jnn_definer;

-- New workers log in with a code sent to their phone, so no password is made.
CREATE FUNCTION create_worker(p_ward int, p_name text, p_phone text, p_max smallint, p_skills int[]) RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE w int := _managed_ward(p_ward); u uuid;
BEGIN
  INSERT INTO users(role,full_name,phone) VALUES ('WORKER',p_name,p_phone) ON CONFLICT DO NOTHING RETURNING id INTO u;
  IF u IS NULL THEN RAISE EXCEPTION 'phone already used'; END IF;
  INSERT INTO worker_profiles(user_id,ward_id,max_open) VALUES (u,w,p_max);
  PERFORM _set_skills(u,p_skills);
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'WORKER_CREATED','user',u::text);
  RETURN u;
END $$;

CREATE FUNCTION update_worker(p_worker uuid, p_name text, p_available boolean, p_max smallint, p_skills int[], p_active boolean) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE w int; t tickets; was boolean;
BEGIN
  SELECT ward_id INTO w FROM worker_profiles WHERE user_id=p_worker;
  IF w IS NULL THEN RAISE EXCEPTION 'not allowed'; END IF;
  PERFORM _managed_ward(w);
  IF num_nulls(p_name,p_available,p_max,p_skills,p_active) > 0 THEN RAISE EXCEPTION 'decision needed'; END IF;
  SELECT is_active INTO was FROM users WHERE id=p_worker FOR UPDATE;
  UPDATE users SET full_name=p_name, is_active=p_active WHERE id=p_worker;
  UPDATE worker_profiles SET is_available=p_available, max_open=p_max WHERE user_id=p_worker;
  PERFORM _set_skills(p_worker,p_skills);
  IF was AND NOT p_active THEN
    UPDATE refresh_sessions SET revoked_at=now() WHERE user_id=p_worker AND revoked_at IS NULL;
    -- Open work goes to someone else. Work that waits for the citizen stays as it is.
    FOR t IN SELECT * FROM tickets WHERE worker_id=p_worker AND status IN ('TODO','IN_PROGRESS','REOPENED') ORDER BY id FOR UPDATE LOOP
      UPDATE tickets SET worker_id=NULL, status='TODO', updated_at=now() WHERE id=t.id;
      PERFORM _log(t.id,'REASSIGNED',t.status,'TODO',ctx_role()::text,NULL);
      PERFORM _start_clock(t.id); PERFORM _auto_assign(t.id);
    END LOOP;
  END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(),'WORKER_CHANGED','user',p_worker::text,jsonb_build_object('active',p_active));
END $$;

-- All changes now go through the functions above, which keep a record.
REVOKE UPDATE (is_available,max_open) ON worker_profiles FROM jnn_app;
REVOKE INSERT, DELETE ON worker_skills FROM jnn_app;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('_managed_ward','_set_skills','create_worker','update_worker') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION create_worker(int,text,text,smallint,int[]), update_worker(uuid,text,boolean,smallint,int[],boolean) TO jnn_app;
