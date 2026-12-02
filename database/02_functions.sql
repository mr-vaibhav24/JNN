-- JNN functions: the ONLY way to create a ticket or change its state.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- Who is asking? The API sets only the user id, per transaction:
--   BEGIN; SELECT set_config('app.user_id', '<uuid>', true); ... COMMIT;
-- Role and ward are read from the tables, so the API cannot pass a wrong ward.
CREATE FUNCTION ctx_user() RETURNS uuid LANGUAGE sql STABLE SET search_path = pg_catalog AS
$$ SELECT nullif(current_setting('app.user_id', true), '')::uuid $$;
CREATE FUNCTION ctx_role() RETURNS jnn.user_role LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT role FROM users WHERE id = ctx_user() AND is_active $$;
CREATE FUNCTION today_ist() RETURNS date LANGUAGE sql STABLE SET search_path = pg_catalog AS
$$ SELECT (now() AT TIME ZONE 'Asia/Kolkata')::date $$;
CREATE FUNCTION ctx_ward() RETURNS int LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT CASE u.role
     WHEN 'PARSHAD' THEN (SELECT t.ward_id FROM parshad_terms t WHERE t.user_id = u.id AND t.during @> today_ist())
     WHEN 'WORKER'  THEN (SELECT w.ward_id FROM worker_profiles w WHERE w.user_id = u.id) END
   FROM users u WHERE u.id = ctx_user() AND u.is_active $$;
CREATE FUNCTION ctx_admin() RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT coalesce(ctx_role() IN ('DEV_ADMIN','NIGAM_ADMIN'), false) $$;
CREATE FUNCTION ctx_parshad_of(w int) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT coalesce(ctx_role() = 'PARSHAD' AND ctx_ward() = w, false) $$;

CREATE FUNCTION find_ward(p geometry) RETURNS int LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT w.id FROM wards w JOIN delimitations d ON d.id = w.delimitation_id
   WHERE d.valid_during @> today_ist() AND ST_Covers(w.boundary, p) ORDER BY w.ward_no LIMIT 1 $$;

-- Adds working minutes, skipping closed hours and holidays (India time).
CREATE FUNCTION add_working_minutes(start_at timestamptz, mins int) RETURNS timestamptz
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t timestamp := start_at AT TIME ZONE 'Asia/Kolkata'; left_over interval := make_interval(mins => mins);
        h working_hours; s timestamp; e timestamp;
BEGIN
  FOR i IN 1..400 LOOP
    SELECT * INTO h FROM working_hours WHERE weekday = extract(dow FROM t);
    IF FOUND AND NOT EXISTS (SELECT FROM holidays WHERE day = t::date) THEN
      s := greatest(t, t::date + h.opens); e := t::date + h.closes;
      IF s < e THEN
        IF e - s >= left_over THEN RETURN (s + left_over) AT TIME ZONE 'Asia/Kolkata'; END IF;
        left_over := left_over - (e - s);
      END IF;
    END IF;
    t := t::date + 1;
  END LOOP;
  RAISE EXCEPTION 'working_hours is not set up';
END $$;

-- ---------- internal helpers (no outside role may call these) ----------
CREATE FUNCTION _log(t uuid, k text, f ticket_status, n ticket_status, who text, msg text) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ INSERT INTO ticket_events(ticket_id,kind,from_status,to_status,actor_id,actor_kind,note)
   VALUES (t,k,f,n,ctx_user(),who,msg) $$;
CREATE FUNCTION _notify_parshad(t tickets, tmpl text, key text) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ INSERT INTO notifications(ticket_id,user_id,template,dedupe_key)
   SELECT t.id, p.user_id, tmpl, key FROM parshad_terms p
   WHERE p.ward_id = t.ward_id AND p.during @> today_ist() ON CONFLICT DO NOTHING $$;
CREATE FUNCTION _start_clock(tid uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE p sla_policies; n timestamptz := now();
BEGIN
  SELECT s.* INTO p FROM tickets t JOIN sla_policies s ON s.category_id=t.category_id AND s.priority=t.priority WHERE t.id=tid;
  IF NOT FOUND THEN RAISE EXCEPTION 'no SLA policy for this category and priority'; END IF;
  UPDATE tickets SET reminder_count=0, escalation_level=0, nigam_at=NULL,
    reminder1_at = CASE WHEN p.round_the_clock THEN n + make_interval(mins=>p.reminder1_min) ELSE add_working_minutes(n,p.reminder1_min) END,
    reminder2_at = CASE WHEN p.round_the_clock THEN n + make_interval(mins=>p.reminder2_min) ELSE add_working_minutes(n,p.reminder2_min) END,
    escalate_at  = CASE WHEN p.round_the_clock THEN n + make_interval(mins=>p.escalate_min)  ELSE add_working_minutes(n,p.escalate_min) END,
    updated_at=n WHERE id=tid;
END $$;
CREATE FUNCTION _auto_assign(tid uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets; w uuid;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=tid FOR UPDATE;
  PERFORM pg_advisory_xact_lock(72001, t.ward_id);  -- one assignment at a time per ward
  SELECT wp.user_id INTO w FROM worker_profiles wp
    JOIN users u ON u.id=wp.user_id AND u.is_active AND u.role='WORKER'
    JOIN worker_skills s ON s.user_id=wp.user_id AND s.category_id=t.category_id
    CROSS JOIN LATERAL (SELECT count(*) n FROM tickets o WHERE o.worker_id=wp.user_id AND o.status IN ('TODO','IN_PROGRESS','REOPENED')) l
   WHERE wp.ward_id=t.ward_id AND wp.is_available AND l.n < wp.max_open ORDER BY l.n, wp.user_id LIMIT 1;
  UPDATE tickets SET worker_id=w, needs_worker=(w IS NULL), updated_at=now() WHERE id=tid RETURNING * INTO t;
  IF w IS NULL THEN
    PERFORM _log(tid,'NO_WORKER',NULL,NULL,'SYSTEM','no available worker');
    PERFORM _notify_parshad(t,'NO_WORKER_AVAILABLE','noworker:'||tid||':'||clock_timestamp());
  ELSE
    PERFORM _log(tid,'ASSIGNED',NULL,NULL,'SYSTEM',NULL);
    INSERT INTO notifications(ticket_id,user_id,template,dedupe_key) VALUES (tid,w,'TASK_ASSIGNED','assign:'||tid||':'||clock_timestamp());
  END IF;
  RETURN w;
END $$;

-- ---------- public (guest) ----------
CREATE FUNCTION submit_complaint(p_key uuid, p_name text, p_mobile_enc bytea, p_mobile_hash bytea, p_ward int,
  p_category int, p_sub1 int, p_sub2 int, p_description text, p_colony text, p_address text, p_landmark text,
  p_location geometry, p_source ticket_source, p_priority ticket_priority, p_directory boolean,
  p_notice text, p_lang text) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE c uuid; t tickets;
BEGIN
  PERFORM pg_advisory_xact_lock(hashtextextended(p_key::text, 0));
  SELECT * INTO t FROM tickets WHERE idempotency_key=p_key;
  IF FOUND THEN
    IF NOT EXISTS (SELECT FROM citizens WHERE id=t.citizen_id AND mobile_hash=p_mobile_hash) THEN RAISE EXCEPTION 'key already used'; END IF;
    RETURN t.ticket_code;
  END IF;
  IF NOT EXISTS (SELECT FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=p_ward AND d.valid_during @> today_ist())
    THEN RAISE EXCEPTION 'ward is not current'; END IF;
  IF NOT EXISTS (SELECT FROM categories WHERE id=p_category AND level=1 AND is_active) THEN RAISE EXCEPTION 'bad category'; END IF;
  IF p_sub1 IS NOT NULL AND NOT EXISTS (SELECT FROM categories WHERE id=p_sub1 AND parent_id=p_category AND is_active) THEN RAISE EXCEPTION 'bad sub-category 1'; END IF;
  IF p_sub2 IS NOT NULL AND NOT EXISTS (SELECT FROM categories WHERE id=p_sub2 AND parent_id=p_sub1 AND is_active) THEN RAISE EXCEPTION 'bad sub-category 2'; END IF;
  -- An unverified guest must not overwrite a name that is already stored.
  INSERT INTO citizens(full_name,mobile_enc,mobile_hash) VALUES (p_name,p_mobile_enc,p_mobile_hash)
    ON CONFLICT (mobile_hash) DO UPDATE SET mobile_hash=EXCLUDED.mobile_hash RETURNING id INTO c;
  INSERT INTO consents(citizen_id,purpose,notice_version,language,channel) VALUES (c,'COMPLAINT',p_notice,p_lang,p_source::text);
  IF p_directory THEN
    INSERT INTO consents(citizen_id,purpose,notice_version,language,channel) VALUES (c,'DIRECTORY',p_notice,p_lang,p_source::text);
    INSERT INTO directory_entries(citizen_id,ward_id,colony,address) VALUES (c,p_ward,p_colony,p_address) ON CONFLICT DO NOTHING;
  END IF;
  INSERT INTO tickets(idempotency_key,ward_id,citizen_id,category_id,subcategory1_id,subcategory2_id,source,priority,description,colony,address,landmark,location)
    VALUES (p_key,p_ward,c,p_category,p_sub1,p_sub2,p_source,p_priority,p_description,p_colony,p_address,p_landmark,p_location) RETURNING * INTO t;
  PERFORM _log(t.id,'CREATED',NULL,'TODO','CITIZEN',NULL);
  PERFORM _start_clock(t.id);
  PERFORM _auto_assign(t.id);
  PERFORM _notify_parshad(t,'TICKET_CREATED','created:parshad:'||t.id);
  INSERT INTO notifications(ticket_id,citizen_id,template,dedupe_key) VALUES (t.id,c,'TICKET_CREATED','created:citizen:'||t.id);
  RETURN t.ticket_code;
END $$;
-- Safe tracking view: no name, phone or address.
CREATE FUNCTION track_ticket(p_code text) RETURNS TABLE(status ticket_status, ward_no smallint, created_at timestamptz, updated_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT t.status, w.ward_no, t.created_at, t.updated_at FROM tickets t JOIN wards w ON w.id=t.ward_id WHERE t.ticket_code=p_code $$;
-- Opening the link only shows a page. This runs when the citizen presses Confirm (POST).
CREATE FUNCTION citizen_decide(p_token_hash bytea, p_approve boolean, p_rating smallint, p_feedback text) RETURNS ticket_status
LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE a approval_requests; t tickets; n ticket_status;
BEGIN
  IF p_approve IS NULL THEN RAISE EXCEPTION 'decision needed'; END IF;
  SELECT x.* INTO t FROM tickets x JOIN approval_requests r ON r.ticket_id=x.id WHERE r.token_hash=p_token_hash FOR UPDATE OF x;
  SELECT * INTO a FROM approval_requests WHERE token_hash=p_token_hash FOR UPDATE;
  IF a.id IS NULL THEN RAISE EXCEPTION 'invalid link'; END IF;
  IF a.decision = 'NO_RESPONSE' AND NOT p_approve AND t.status='AUTO_CLOSED' AND t.closed_at > now()-interval '7 days'
     AND NOT EXISTS (SELECT FROM approval_requests r WHERE r.ticket_id=t.id AND r.created_at > a.created_at) THEN NULL;
  ELSIF a.decision IS NOT NULL OR t.status <> 'PENDING_APPROVAL' THEN RAISE EXCEPTION 'link already used';
  END IF;
  n := CASE WHEN p_approve THEN 'CLOSED' ELSE 'REOPENED' END;
  IF p_approve AND p_rating IS NULL THEN RAISE EXCEPTION 'rating needed'; END IF;
  IF NOT p_approve AND coalesce(trim(p_feedback),'')='' THEN RAISE EXCEPTION 'reason needed'; END IF;
  UPDATE approval_requests SET decision=CASE WHEN p_approve THEN 'APPROVED' ELSE 'REJECTED' END,
    decided_at=clock_timestamp(), rating=CASE WHEN p_approve THEN p_rating END, feedback=p_feedback WHERE id=a.id;
  UPDATE tickets SET status=n, closed_at=CASE WHEN p_approve THEN now() END,
    reopen_count=reopen_count+CASE WHEN p_approve THEN 0 ELSE 1 END, updated_at=now() WHERE id=t.id;
  PERFORM _log(t.id,CASE WHEN p_approve THEN 'APPROVED' ELSE 'REOPENED' END,t.status,n,'CITIZEN',p_feedback);
  IF NOT p_approve THEN
    PERFORM _start_clock(t.id);
    PERFORM _notify_parshad(t,'TICKET_REOPENED','reopen:'||a.id);
  END IF;
  RETURN n;
END $$;

-- ---------- staff ----------
CREATE FUNCTION worker_start(tid uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=tid FOR UPDATE;
  IF ctx_role() IS DISTINCT FROM 'WORKER' OR t.worker_id IS DISTINCT FROM ctx_user() THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.status NOT IN ('TODO','REOPENED') THEN RAISE EXCEPTION 'wrong status'; END IF;
  UPDATE tickets SET status='IN_PROGRESS', updated_at=now() WHERE id=tid;
  PERFORM _log(tid,'STARTED',t.status,'IN_PROGRESS','WORKER',NULL);
END $$;
-- The API makes a random token, sends it to the citizen, and stores only its hash.
CREATE FUNCTION worker_finish(tid uuid, p_token_hash bytea) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=tid FOR UPDATE;
  IF ctx_role() IS DISTINCT FROM 'WORKER' OR t.worker_id IS DISTINCT FROM ctx_user() THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.status <> 'IN_PROGRESS' THEN RAISE EXCEPTION 'wrong status'; END IF;
  IF NOT EXISTS (SELECT FROM attachments a WHERE a.ticket_id=tid AND a.kind='AFTER' AND a.uploaded_by=ctx_user() AND a.location IS NOT NULL
      AND a.created_at > coalesce((SELECT max(decided_at) FROM approval_requests r WHERE r.ticket_id=tid),'-infinity'))
    THEN RAISE EXCEPTION 'new geo-tagged after photo needed'; END IF;
  INSERT INTO approval_requests(ticket_id,token_hash) VALUES (tid,p_token_hash);
  UPDATE tickets SET status='PENDING_APPROVAL', updated_at=now() WHERE id=tid;
  PERFORM _log(tid,'FINISHED','IN_PROGRESS','PENDING_APPROVAL','WORKER',NULL);
END $$;
CREATE FUNCTION reassign_worker(tid uuid, w uuid, why text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=tid FOR UPDATE;
  IF NOT (ctx_admin() OR ctx_parshad_of(t.ward_id)) THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.status NOT IN ('TODO','IN_PROGRESS','REOPENED') THEN RAISE EXCEPTION 'wrong status'; END IF;
  IF NOT EXISTS (SELECT FROM worker_profiles p JOIN users u ON u.id=p.user_id WHERE p.user_id=w AND p.ward_id=t.ward_id AND u.is_active AND u.role='WORKER')
    THEN RAISE EXCEPTION 'worker is not in this ward'; END IF;
  UPDATE tickets SET worker_id=w, needs_worker=false, status='TODO' WHERE id=tid;
  PERFORM _start_clock(tid);
  PERFORM _log(tid,'REASSIGNED',t.status,'TODO',ctx_role()::text,why);
  INSERT INTO notifications(ticket_id,user_id,template,dedupe_key) VALUES (tid,w,'TASK_ASSIGNED','assign:'||tid||':'||clock_timestamp());
END $$;
CREATE FUNCTION request_transfer(tid uuid, to_ward int, why text) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets; r bigint;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=tid FOR UPDATE;
  IF NOT (ctx_admin() OR ctx_parshad_of(t.ward_id)) THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO ticket_transfers(ticket_id,from_ward_id,to_ward_id,requested_by,reason) VALUES (tid,t.ward_id,to_ward,ctx_user(),why) RETURNING id INTO r;
  RETURN r;
END $$;
CREATE FUNCTION decide_transfer(p_id bigint, ok boolean) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE r ticket_transfers; t tickets;
BEGIN
  IF NOT ctx_admin() OR ok IS NULL THEN RAISE EXCEPTION 'not allowed'; END IF;
  SELECT x.* INTO t FROM tickets x JOIN ticket_transfers q ON q.ticket_id=x.id WHERE q.id=p_id FOR UPDATE OF x;
  SELECT * INTO r FROM ticket_transfers WHERE id=p_id AND state='REQUESTED' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'no open request'; END IF;
  UPDATE ticket_transfers SET state=CASE WHEN ok THEN 'APPROVED' ELSE 'REJECTED' END, decided_by=ctx_user() WHERE id=p_id;
  IF ok THEN
    IF t.status NOT IN ('TODO','IN_PROGRESS','REOPENED') THEN RAISE EXCEPTION 'wrong status'; END IF;
    IF NOT EXISTS (SELECT FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=r.to_ward_id AND d.valid_during @> today_ist()) THEN RAISE EXCEPTION 'ward is not current'; END IF;
    UPDATE tickets SET ward_id=r.to_ward_id, worker_id=NULL, status='TODO' WHERE id=t.id RETURNING * INTO t;
    UPDATE ai_calls SET ward_id=r.to_ward_id WHERE ticket_id=t.id;
    PERFORM _log(t.id,'TRANSFERRED',NULL,'TODO','ADMIN',r.reason);
    PERFORM _start_clock(t.id); PERFORM _auto_assign(t.id);
    PERFORM _notify_parshad(t,'TICKET_TRANSFERRED','transfer:'||p_id);
  END IF;
END $$;
CREATE FUNCTION merge_duplicate(dup uuid, main uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE d tickets; m tickets;
BEGIN
  PERFORM 1 FROM tickets WHERE id IN (dup,main) ORDER BY id FOR UPDATE;
  SELECT * INTO d FROM tickets WHERE id=dup; SELECT * INTO m FROM tickets WHERE id=main;
  IF NOT (ctx_admin() OR ctx_parshad_of(d.ward_id)) THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF dup=main OR d.ward_id IS DISTINCT FROM m.ward_id OR d.category_id IS DISTINCT FROM m.category_id
     OR d.status NOT IN ('TODO','IN_PROGRESS','REOPENED') OR m.closed_at IS NOT NULL
     OR EXISTS (SELECT FROM tickets WHERE duplicate_of=dup) THEN RAISE EXCEPTION 'cannot merge these tickets'; END IF;
  UPDATE tickets SET status='DUPLICATE', duplicate_of=main, closed_at=now(), updated_at=now() WHERE id=dup;
  PERFORM _log(dup,'MERGED',d.status,'DUPLICATE',ctx_role()::text,m.ticket_code);
  INSERT INTO notifications(ticket_id,citizen_id,template,payload,dedupe_key) VALUES (dup,d.citizen_id,'TICKET_MERGED',jsonb_build_object('main',m.ticket_code),'merge:'||dup);
END $$;
CREATE FUNCTION admin_close(tid uuid, why text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets;
BEGIN
  IF NOT ctx_admin() OR coalesce(trim(why),'')='' THEN RAISE EXCEPTION 'admin and reason needed'; END IF;
  SELECT * INTO t FROM tickets WHERE id=tid AND closed_at IS NULL FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'already closed'; END IF;
  UPDATE approval_requests SET decision='CANCELLED', decided_at=clock_timestamp() WHERE ticket_id=tid AND decision IS NULL;
  UPDATE tickets SET status='CLOSED', closed_at=now(), updated_at=now() WHERE id=tid;
  PERFORM _log(tid,'ADMIN_CLOSED',t.status,'CLOSED',ctx_role()::text,why);
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details) VALUES (ctx_user(),'ADMIN_CLOSE','ticket',tid::text,jsonb_build_object('reason',why));
END $$;
CREATE FUNCTION write_audit(p_action text, p_type text, p_id text, p_details jsonb) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF ctx_role() IS NULL THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id,details) VALUES (ctx_user(),p_action,p_type,p_id,coalesce(p_details,'{}'));
END $$;

-- ---------- background jobs: safe to run every minute, and more than once ----------
CREATE FUNCTION run_sla() RETURNS int LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets; n int := 0; mins int;
BEGIN
  FOR t IN SELECT * FROM tickets WHERE status IN ('TODO','IN_PROGRESS','REOPENED') AND (
      (reminder_count=0 AND reminder1_at<=now()) OR (reminder_count=1 AND reminder2_at<=now())
      OR (reminder_count=2 AND escalation_level=0 AND escalate_at<=now()) OR (escalation_level=1 AND nigam_at<=now()))
    ORDER BY escalate_at LIMIT 500 FOR UPDATE SKIP LOCKED LOOP
    n := n+1;
    IF t.reminder_count < 2 THEN
      UPDATE tickets SET reminder_count=reminder_count+1 WHERE id=t.id;
      IF t.worker_id IS NOT NULL THEN
        INSERT INTO notifications(ticket_id,user_id,template,dedupe_key)
        VALUES (t.id,t.worker_id,'REMINDER_'||(t.reminder_count+1),'rem:'||t.id||':'||t.escalate_at||':'||(t.reminder_count+1)) ON CONFLICT DO NOTHING;
      END IF;
      PERFORM _log(t.id,'REMINDER_'||(t.reminder_count+1),NULL,NULL,'SYSTEM',NULL);
    ELSIF t.escalation_level=0 THEN
      SELECT nigam_after_escalation_min INTO mins FROM sla_policies WHERE category_id=t.category_id AND priority=t.priority;
      UPDATE tickets SET escalation_level=1, nigam_at=now()+make_interval(mins=>mins) WHERE id=t.id;
      PERFORM _notify_parshad(t,'ESCALATED','esc1:'||t.id||':'||t.escalate_at);
      PERFORM _log(t.id,'ESCALATED_PARSHAD',NULL,NULL,'SYSTEM',NULL);
    ELSE
      UPDATE tickets SET escalation_level=2 WHERE id=t.id;
      INSERT INTO notifications(ticket_id,user_id,template,dedupe_key) SELECT t.id,u.id,'SLA_BREACHED','esc2:'||t.id||':'||t.escalate_at||':'||u.id
        FROM users u WHERE u.role='NIGAM_ADMIN' AND u.is_active ON CONFLICT DO NOTHING;
      PERFORM _log(t.id,'SLA_BREACHED',NULL,NULL,'SYSTEM',NULL);
    END IF;
  END LOOP;
  RETURN n;
END $$;
CREATE FUNCTION run_auto_close() RETURNS int LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE r record; n int := 0;
BEGIN
  INSERT INTO notifications(ticket_id,citizen_id,template,dedupe_key)
    SELECT t.id,t.citizen_id,'APPROVAL_REMINDER','apprem:'||a.id FROM approval_requests a JOIN tickets t ON t.id=a.ticket_id
    WHERE a.decision IS NULL AND a.reminded_at IS NULL AND a.remind_at<=now() ON CONFLICT DO NOTHING;
  UPDATE approval_requests SET reminded_at=now() WHERE decision IS NULL AND reminded_at IS NULL AND remind_at<=now();
  FOR r IN SELECT t.id tid, a.id aid FROM tickets t JOIN approval_requests a ON a.ticket_id=t.id
    WHERE a.decision IS NULL AND a.auto_close_at<=now() AND t.status='PENDING_APPROVAL' FOR UPDATE OF t SKIP LOCKED LOOP
    UPDATE approval_requests SET decision='NO_RESPONSE', decided_at=clock_timestamp() WHERE id=r.aid AND decision IS NULL;
    CONTINUE WHEN NOT FOUND;
    UPDATE tickets SET status='AUTO_CLOSED', closed_at=now(), updated_at=now() WHERE id=r.tid;
    PERFORM _log(r.tid,'AUTO_CLOSED','PENDING_APPROVAL','AUTO_CLOSED','SYSTEM',NULL); n := n+1;
  END LOOP;
  RETURN n;
END $$;
