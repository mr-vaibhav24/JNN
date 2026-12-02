-- Daily files for workers and calls (JNN-027) and Neha's numbers (JNN-008).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

CREATE FUNCTION export_workers() RETURNS TABLE(worker text, ward_no smallint, active boolean, open bigint, closed bigint, late bigint, avg_hours float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT u.full_name, w.ward_no, u.is_active,
    count(t.id) FILTER (WHERE t.status IN ('TODO','IN_PROGRESS','REOPENED')),
    count(t.id) FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')),
    count(t.id) FILTER (WHERE t.status IN ('TODO','IN_PROGRESS','REOPENED') AND t.escalate_at < now()),
    CAST(round(avg(extract(epoch FROM t.closed_at-t.created_at)/3600) FILTER (WHERE t.status IN ('CLOSED','AUTO_CLOSED')),1) AS float8)
  FROM worker_profiles p JOIN users u ON u.id=p.user_id JOIN wards w ON w.id=p.ward_id LEFT JOIN tickets t ON t.worker_id=u.id
  GROUP BY u.id, u.full_name, w.ward_no, u.is_active ORDER BY w.ward_no, u.full_name $$;

-- Never the words of a call.
CREATE FUNCTION export_calls() RETURNS TABLE(started_at timestamptz, ended_at timestamptz, seconds int, direction text, channel text, ward_no smallint, ticket_code text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT c.created_at, c.ended_at, c.duration_sec, c.direction, c.channel, w.ward_no, t.ticket_code
  FROM ai_calls c LEFT JOIN wards w ON w.id=c.ward_id LEFT JOIN tickets t ON t.id=c.ticket_id
  ORDER BY c.created_at DESC LIMIT 200000 $$;

-- Numbers only. A call that did not end within 15 minutes was broken: the longest call is 10 minutes.
CREATE FUNCTION neha_status() RETURNS TABLE(calls_now bigint, calls_today bigint, calls_month bigint, filed_month bigint, broken_month bigint, seconds_month bigint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT count(*) FILTER (WHERE ended_at IS NULL AND created_at > now()-interval '15 minutes'),
    count(*) FILTER (WHERE (created_at AT TIME ZONE 'Asia/Kolkata')::date = today_ist()),
    count(*), count(ticket_id),
    count(*) FILTER (WHERE ended_at IS NULL AND created_at <= now()-interval '15 minutes'),
    coalesce(sum(duration_sec),0)
  FROM ai_calls WHERE created_at > now()-interval '30 days' $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('export_workers','export_calls','neha_status') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
    EXECUTE 'GRANT EXECUTE ON FUNCTION '||r.f||' TO jnn_jobs';
  END LOOP;
END $$;
