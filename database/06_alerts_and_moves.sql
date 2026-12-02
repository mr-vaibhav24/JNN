-- Reliable alerts (JNN-042) and telling people about moved tickets (JNN-039).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- ---------- alerts ----------
ALTER TABLE notifications ADD COLUMN failed_at timestamptz;   -- gave up: a person must look
ALTER TABLE notifications ADD COLUMN skipped_at timestamptz;  -- no longer needed
CREATE INDEX ON notifications (send_after) WHERE sent_at IS NULL AND failed_at IS NULL AND skipped_at IS NULL;
REVOKE SELECT, UPDATE ON notifications FROM jnn_jobs;
REVOKE UPDATE (attempts,sent_at,last_error,send_after) ON notifications FROM jnn_jobs;
DROP POLICY p ON notifications;
DROP POLICY u ON notifications;

-- Takes some waiting alerts and hides them for 2 minutes. If the server stops before
-- "done" is saved, the alert comes back and is tried again. So an alert may arrive twice,
-- but it is never lost.
CREATE FUNCTION alerts_claim(p_count int) RETURNS TABLE(id bigint, attempt smallint, template text, payload jsonb, dedupe_key text,
  ticket_code text, staff_phone text, citizen_mobile bytea, link_nonce text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
#variable_conflict use_column
BEGIN
  -- Reminders about finished work, links already used, and removed people are not sent.
  UPDATE notifications n SET skipped_at=now()
  WHERE n.sent_at IS NULL AND n.failed_at IS NULL AND n.skipped_at IS NULL AND n.send_after<=now() AND (
    (n.template IN ('REMINDER_1','REMINDER_2','ESCALATED','SLA_BREACHED','TASK_ASSIGNED','NO_WORKER_AVAILABLE')
      AND EXISTS (SELECT FROM tickets t WHERE t.id=n.ticket_id AND t.status NOT IN ('TODO','IN_PROGRESS','REOPENED')))
    OR (n.template IN ('REMINDER_1','REMINDER_2','TASK_ASSIGNED')
      AND EXISTS (SELECT FROM tickets t WHERE t.id=n.ticket_id AND t.worker_id IS DISTINCT FROM n.user_id))
    OR (n.template IN ('APPROVAL_REQUEST','APPROVAL_REMINDER')
      AND NOT EXISTS (SELECT FROM approval_requests a WHERE a.ticket_id=n.ticket_id AND a.decision IS NULL))
    OR EXISTS (SELECT FROM users u WHERE u.id=n.user_id AND NOT u.is_active)
    OR EXISTS (SELECT FROM citizens c WHERE c.id=n.citizen_id AND c.erased_at IS NOT NULL));
  RETURN QUERY
  WITH picked AS (
    SELECT n.id FROM notifications n
    WHERE n.sent_at IS NULL AND n.failed_at IS NULL AND n.skipped_at IS NULL AND n.send_after<=now()
    ORDER BY n.send_after, n.id LIMIT p_count FOR UPDATE SKIP LOCKED),
  taken AS (
    UPDATE notifications n SET attempts=n.attempts+1, send_after=now()+interval '2 minutes'
    FROM picked WHERE n.id=picked.id RETURNING n.*)
  SELECT k.id, k.attempts, k.template, k.payload, k.dedupe_key, t.ticket_code, u.phone, c.mobile_enc, a.link_nonce
  FROM taken k LEFT JOIN tickets t ON t.id=k.ticket_id LEFT JOIN users u ON u.id=k.user_id LEFT JOIN citizens c ON c.id=k.citizen_id
    LEFT JOIN approval_requests a ON a.ticket_id=k.ticket_id AND a.decision IS NULL AND k.template IN ('APPROVAL_REQUEST','APPROVAL_REMINDER')
  ORDER BY k.id;
END $$;
-- The attempt number stops a slow old worker from changing a newer try.
CREATE FUNCTION alert_done(p_id bigint, p_attempt smallint) RETURNS boolean
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  WITH x AS (UPDATE notifications SET sent_at=now(), last_error=NULL WHERE id=p_id AND attempts=p_attempt AND sent_at IS NULL RETURNING 1)
  SELECT EXISTS (SELECT FROM x) $$;
-- Waits 1, 2, 4 ... 60 minutes between tries. Gives up after 12 tries (about 7 hours).
CREATE FUNCTION alert_failed(p_id bigint, p_attempt smallint, p_error text) RETURNS boolean
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  WITH x AS (UPDATE notifications SET last_error=left(p_error,200),
      send_after=now()+make_interval(mins => least(60, power(2, p_attempt-1)::int)),
      failed_at=CASE WHEN p_attempt>=12 THEN now() END
    WHERE id=p_id AND attempts=p_attempt AND sent_at IS NULL AND failed_at IS NULL RETURNING 1)
  SELECT EXISTS (SELECT FROM x) $$;
-- For the health page and monitoring: numbers only.
CREATE FUNCTION alerts_status() RETURNS TABLE(waiting bigint, late bigint, failed bigint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT count(*) FILTER (WHERE sent_at IS NULL AND failed_at IS NULL AND skipped_at IS NULL),
    count(*) FILTER (WHERE sent_at IS NULL AND failed_at IS NULL AND skipped_at IS NULL AND send_after < now()-interval '10 minutes'),
    count(*) FILTER (WHERE failed_at IS NOT NULL) FROM notifications $$;

-- ---------- moves: same rules as before, plus alerts and clearer checks ----------
CREATE OR REPLACE FUNCTION request_transfer(tid uuid, to_ward int, why text) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets; r bigint;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=tid FOR UPDATE;
  IF NOT FOUND OR NOT (ctx_admin() OR ctx_parshad_of(t.ward_id)) THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.status NOT IN ('TODO','IN_PROGRESS','REOPENED') THEN RAISE EXCEPTION 'wrong status'; END IF;
  IF coalesce(trim(why),'')='' THEN RAISE EXCEPTION 'reason needed'; END IF;
  IF to_ward=t.ward_id OR NOT EXISTS (SELECT FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=to_ward AND d.valid_during @> today_ist())
    THEN RAISE EXCEPTION 'ward is not current'; END IF;
  IF EXISTS (SELECT FROM ticket_transfers WHERE ticket_id=tid AND state='REQUESTED') THEN RAISE EXCEPTION 'move already requested'; END IF;
  INSERT INTO ticket_transfers(ticket_id,from_ward_id,to_ward_id,requested_by,reason) VALUES (tid,t.ward_id,to_ward,ctx_user(),why) RETURNING id INTO r;
  INSERT INTO notifications(ticket_id,user_id,template,dedupe_key)
    SELECT tid,u.id,'TRANSFER_REQUESTED','transferreq:'||r||':'||u.id FROM users u WHERE u.role='NIGAM_ADMIN' AND u.is_active;
  RETURN r;
END $$;
CREATE OR REPLACE FUNCTION decide_transfer(p_id bigint, ok boolean) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE r ticket_transfers; t tickets;
BEGIN
  IF NOT ctx_admin() OR ok IS NULL THEN RAISE EXCEPTION 'not allowed'; END IF;
  SELECT x.* INTO t FROM tickets x JOIN ticket_transfers q ON q.ticket_id=x.id WHERE q.id=p_id FOR UPDATE OF x;
  SELECT * INTO r FROM ticket_transfers WHERE id=p_id AND state='REQUESTED' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'no open request'; END IF;
  UPDATE ticket_transfers SET state=CASE WHEN ok THEN 'APPROVED' ELSE 'REJECTED' END, decided_by=ctx_user() WHERE id=p_id;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details)
    VALUES (ctx_user(),CASE WHEN ok THEN 'MOVE_APPROVED' ELSE 'MOVE_REJECTED' END,'ticket',t.id::text,jsonb_build_object('from',r.from_ward_id,'to',r.to_ward_id));
  IF ok THEN
    IF t.status NOT IN ('TODO','IN_PROGRESS','REOPENED') THEN RAISE EXCEPTION 'wrong status'; END IF;
    IF NOT EXISTS (SELECT FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=r.to_ward_id AND d.valid_during @> today_ist()) THEN RAISE EXCEPTION 'ward is not current'; END IF;
    UPDATE tickets SET ward_id=r.to_ward_id, worker_id=NULL, status='TODO', updated_at=now() WHERE id=t.id RETURNING * INTO t;
    UPDATE ai_calls SET ward_id=r.to_ward_id WHERE ticket_id=t.id;
    PERFORM _log(t.id,'TRANSFERRED',NULL,'TODO','ADMIN',r.reason);
    PERFORM _start_clock(t.id); PERFORM _auto_assign(t.id);
    PERFORM _notify_parshad(t,'TICKET_TRANSFERRED','transfer:'||p_id);
    INSERT INTO notifications(ticket_id,citizen_id,template,payload,dedupe_key)
      SELECT t.id,t.citizen_id,'TICKET_TRANSFERRED',jsonb_build_object('ward_no',w.ward_no),'transfer:citizen:'||p_id FROM wards w WHERE w.id=t.ward_id;
  ELSE
    INSERT INTO notifications(ticket_id,user_id,template,dedupe_key) VALUES (t.id,r.requested_by,'TRANSFER_REJECTED','transferno:'||p_id);
  END IF;
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('alerts_claim','alert_done','alert_failed','alerts_status') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION alerts_claim(int), alert_done(bigint,smallint), alert_failed(bigint,smallint,text), alerts_status() TO jnn_jobs;
