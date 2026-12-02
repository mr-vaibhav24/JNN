-- Parshads, goals, ward events and public numbers (JNN-008, 010, 019, 021).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- ---------- Parshads ----------
CREATE FUNCTION _current_ward(p_ward int) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT ctx_admin() THEN RAISE EXCEPTION 'not allowed'; END IF;
  -- The lock stops two admins from changing the same ward at one time.
  PERFORM FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=p_ward AND d.valid_during @> today_ist() FOR UPDATE OF w;
  IF NOT FOUND THEN RAISE EXCEPTION 'ward is not current'; END IF;
END $$;

-- The person loses access at once. The record of their term stays.
CREATE FUNCTION _end_term(p_ward int) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE u uuid;
BEGIN
  UPDATE parshad_terms SET during=daterange(lower(during), greatest(lower(during), today_ist()))
    WHERE ward_id=p_ward AND during @> today_ist() RETURNING user_id INTO u;
  IF u IS NULL THEN RETURN; END IF;
  UPDATE users SET is_active=false WHERE id=u;
  UPDATE refresh_sessions SET revoked_at=now() WHERE user_id=u AND revoked_at IS NULL;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(),'PARSHAD_REMOVED','user',u::text,jsonb_build_object('ward_id',p_ward));
END $$;

CREATE FUNCTION end_parshad(p_ward int) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  PERFORM _current_ward(p_ward);
  PERFORM _end_term(p_ward);
END $$;

-- Parshads log in with a code sent to their phone, so no password is made.
CREATE FUNCTION set_parshad(p_ward int, p_name text, p_phone text) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE u users; n uuid;
BEGIN
  PERFORM _current_ward(p_ward);
  SELECT * INTO u FROM users WHERE phone=p_phone FOR UPDATE;
  IF u.id IS NOT NULL THEN
    IF u.role <> 'PARSHAD' THEN RAISE EXCEPTION 'phone already used'; END IF;
    IF EXISTS (SELECT FROM parshad_terms WHERE user_id=u.id AND ward_id=p_ward AND during @> today_ist()) THEN
      UPDATE users SET full_name=p_name, is_active=true WHERE id=u.id;   -- same person: only the name is corrected
      INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
        VALUES (ctx_user(),'PARSHAD_CHANGED','user',u.id::text,jsonb_build_object('ward_id',p_ward));
      RETURN u.id;
    END IF;
    IF EXISTS (SELECT FROM parshad_terms WHERE user_id=u.id AND during @> today_ist()) THEN RAISE EXCEPTION 'phone already used'; END IF;
  END IF;
  PERFORM _end_term(p_ward);
  IF u.id IS NOT NULL THEN
    UPDATE users SET full_name=p_name, is_active=true WHERE id=u.id RETURNING id INTO n;
  ELSE
    INSERT INTO users(role,full_name,phone) VALUES ('PARSHAD',p_name,p_phone) ON CONFLICT DO NOTHING RETURNING id INTO n;
    IF n IS NULL THEN RAISE EXCEPTION 'phone already used'; END IF;
  END IF;
  INSERT INTO parshad_terms(user_id,ward_id,during) VALUES (n,p_ward,daterange(today_ist(),NULL));
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(),'PARSHAD_ADDED','user',n::text,jsonb_build_object('ward_id',p_ward));
  RETURN n;
END $$;

-- A Parshad writes the text on their own public page.
CREATE FUNCTION set_profile(p_about text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'PARSHAD' THEN RAISE EXCEPTION 'not allowed'; END IF;
  UPDATE parshad_terms SET profile=profile || jsonb_build_object('about',p_about) WHERE user_id=ctx_user() AND during @> today_ist();
  IF NOT FOUND THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'PROFILE_CHANGED','user',ctx_user()::text);
END $$;

-- ---------- ward events ----------
-- Event photos are public. This stops a private complaint photo from ever being used as one.
CREATE FUNCTION _event_photos() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF TG_OP IN ('UPDATE','DELETE') THEN
    INSERT INTO files_to_delete(object_key)
      SELECT k FROM unnest(OLD.photo_keys) k WHERE TG_OP='DELETE' OR NOT k = ANY(NEW.photo_keys) ON CONFLICT DO NOTHING;
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  IF cardinality(NEW.photo_keys) > 6 THEN RAISE EXCEPTION 'too many photos'; END IF;
  IF EXISTS (SELECT FROM unnest(NEW.photo_keys) k WHERE k IS NULL OR k !~ '^events/[0-9a-f]{64}\.jpg$') THEN RAISE EXCEPTION 'not allowed'; END IF;
  -- A photo belongs to one event only, so deleting one event never breaks another.
  IF EXISTS (SELECT FROM ward_events e WHERE e.id<>NEW.id AND e.photo_keys && NEW.photo_keys) THEN RAISE EXCEPTION 'not allowed'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER event_photos BEFORE INSERT OR UPDATE OR DELETE ON ward_events FOR EACH ROW EXECUTE FUNCTION _event_photos();
CREATE INDEX ON ward_events (ward_id, event_date DESC);

-- ---------- public numbers: never about one person, except the name of the Parshad ----------
CREATE FUNCTION public_stats() RETURNS TABLE(total bigint, open bigint, closed bigint, avg_hours float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT count(*), count(*) FILTER (WHERE closed_at IS NULL), count(*) FILTER (WHERE status IN ('CLOSED','AUTO_CLOSED')),
    round(avg(extract(epoch FROM closed_at-created_at)/3600) FILTER (WHERE status IN ('CLOSED','AUTO_CLOSED')),1)::float8
  FROM tickets WHERE status<>'DUPLICATE' $$;

CREATE FUNCTION public_ward(p_no int) RETURNS TABLE(id int, ward_no smallint, name text, name_hi text, zone text, zone_hi text,
  parshad text, about text, total bigint, open bigint, closed bigint, avg_hours float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT w.id, w.ward_no, w.name, w.name_hi, z.name, z.name_hi, p.full_name, p.about, x.total, x.open, x.closed, x.hours
  FROM wards w JOIN delimitations d ON d.id=w.delimitation_id JOIN zones z ON z.id=w.zone_id
  LEFT JOIN LATERAL (SELECT u.full_name, t.profile->>'about' AS about FROM parshad_terms t JOIN users u ON u.id=t.user_id
    WHERE t.ward_id=w.id AND t.during @> today_ist() AND u.is_active) p ON true
  CROSS JOIN LATERAL (SELECT count(*) AS total, count(*) FILTER (WHERE closed_at IS NULL) AS open,
    count(*) FILTER (WHERE status IN ('CLOSED','AUTO_CLOSED')) AS closed,
    round(avg(extract(epoch FROM closed_at-created_at)/3600) FILTER (WHERE status IN ('CLOSED','AUTO_CLOSED')),1)::float8 AS hours
    FROM tickets t WHERE t.ward_id=w.id AND t.status<>'DUPLICATE') x
  WHERE w.ward_no=p_no AND d.valid_during @> today_ist() $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('_current_ward','_end_term','end_parshad','set_parshad','set_profile','_event_photos','public_stats','public_ward') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION end_parshad(int), set_parshad(int,text,text), set_profile(text) TO jnn_app;
GRANT EXECUTE ON FUNCTION public_stats(), public_ward(int) TO jnn_public;
