-- Deadlines and holidays that an admin may change, and the planned times that everyone may read.
\set ON_ERROR_STOP on
-- A change is for new clocks only: work that is already running keeps its deadline.
SET search_path = jnn, public;
GRANT DELETE ON holidays TO jnn_definer;

CREATE FUNCTION time_limits() RETURNS TABLE(category_id int, priority ticket_priority, reminder1_min int, reminder2_min int,
  escalate_min int, nigam_min int, round_the_clock boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT s.category_id, s.priority, s.reminder1_min, s.reminder2_min, s.escalate_min, s.nigam_after_escalation_min, s.round_the_clock
  FROM sla_policies s JOIN categories c ON c.id=s.category_id
  WHERE c.is_active ORDER BY c.id, s.priority $$;

CREATE FUNCTION set_time_limit(p_category int, p_priority ticket_priority, p_r1 int, p_r2 int, p_escalate int, p_nigam int, p_clock boolean)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE old sla_policies;
BEGIN
  IF ctx_role() IS DISTINCT FROM 'NIGAM_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF NOT (p_r1 >= 30 AND p_r1 < p_r2 AND p_r2 < p_escalate AND p_escalate <= 43200 AND p_nigam BETWEEN 60 AND 43200)
    THEN RAISE EXCEPTION 'bad time limit'; END IF;
  SELECT * INTO old FROM sla_policies WHERE category_id=p_category AND priority=p_priority FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'bad category'; END IF;
  UPDATE sla_policies SET reminder1_min=p_r1, reminder2_min=p_r2, escalate_min=p_escalate,
    nigam_after_escalation_min=p_nigam, round_the_clock=p_clock WHERE category_id=p_category AND priority=p_priority;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details) VALUES (ctx_user(),'TIME_LIMIT_SET','category',p_category::text,
    jsonb_build_object('priority',p_priority,'old',old.escalate_min,'new',p_escalate));
END $$;

CREATE FUNCTION office_hours() RETURNS TABLE(weekday smallint, opens time, closes time)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT h.weekday, h.opens, h.closes FROM working_hours h WHERE ctx_role() IS NOT NULL ORDER BY 1 $$;
CREATE FUNCTION office_holidays() RETURNS TABLE(day date, name text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT h.day, h.name FROM holidays h WHERE ctx_role() IS NOT NULL AND h.day >= today_ist() ORDER BY 1 $$;
CREATE FUNCTION set_holiday(p_day date, p_name text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'NIGAM_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF p_day < today_ist() OR p_day > today_ist() + 400 THEN RAISE EXCEPTION 'bad day'; END IF;
  LOCK TABLE holidays IN SHARE ROW EXCLUSIVE MODE;
  -- Too many holidays would stop every clock.
  IF (SELECT count(*) FROM holidays WHERE day >= today_ist()) >= 40 THEN RAISE EXCEPTION 'too many holidays'; END IF;
  INSERT INTO holidays(day,name) VALUES (p_day,p_name) ON CONFLICT (day) DO UPDATE SET name=EXCLUDED.name;
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'HOLIDAY_SET','day',p_day::text);
END $$;
CREATE FUNCTION drop_holiday(p_day date) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS DISTINCT FROM 'NIGAM_ADMIN' THEN RAISE EXCEPTION 'not allowed'; END IF;
  DELETE FROM holidays WHERE day=p_day AND day >= today_ist();
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'HOLIDAY_REMOVED','day',p_day::text);
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('time_limits','set_time_limit','office_hours','office_holidays','set_holiday','drop_holiday') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION time_limits(), office_hours(), office_holidays(), set_holiday(date,text), drop_holiday(date),
  set_time_limit(int,ticket_priority,int,int,int,int,boolean) TO jnn_app;
GRANT EXECUTE ON FUNCTION time_limits() TO jnn_public;
