-- JNN security: ownership, permissions and Row-Level Security.
\set ON_ERROR_STOP on
SET search_path = jnn, public;
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT tablename t FROM pg_tables WHERE schemaname='jnn' LOOP
    EXECUTE format('ALTER TABLE jnn.%I OWNER TO jnn_owner', r.t);
    EXECUTE format('ALTER TABLE jnn.%I ENABLE ROW LEVEL SECURITY', r.t);
    EXECUTE format('ALTER TABLE jnn.%I FORCE ROW LEVEL SECURITY', r.t);
  END LOOP;
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
ALTER SEQUENCE ticket_no_seq OWNER TO jnn_owner;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA jnn TO jnn_owner, jnn_definer, jnn_app, jnn_public, jnn_jobs;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA jnn TO jnn_definer;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA jnn TO jnn_definer;
REVOKE UPDATE ON ticket_events, audit_log FROM jnn_definer;   -- history can never be edited

-- Functions each role may call
GRANT EXECUTE ON FUNCTION ctx_user(), ctx_role(), ctx_ward(), ctx_admin(), ctx_parshad_of(int), today_ist(), find_ward(geometry) TO jnn_app, jnn_public, jnn_jobs;
GRANT EXECUTE ON FUNCTION track_ticket(text), citizen_decide(bytea,boolean,smallint,text),
  submit_complaint(uuid,text,bytea,bytea,int,int,int,int,text,text,text,text,geometry,ticket_source,ticket_priority,boolean,text,text) TO jnn_public;
GRANT EXECUTE ON FUNCTION worker_start(uuid), worker_finish(uuid,bytea), reassign_worker(uuid,uuid,text), request_transfer(uuid,int,text),
  decide_transfer(bigint,boolean), merge_duplicate(uuid,uuid), admin_close(uuid,text), write_audit(text,text,text,jsonb) TO jnn_app;
GRANT EXECUTE ON FUNCTION run_sla(), run_auto_close() TO jnn_jobs;

-- Public reference data: anyone may read
GRANT SELECT ON zones, delimitations, wards, localities, categories TO jnn_app, jnn_public, jnn_jobs;
CREATE POLICY read_all ON zones FOR SELECT USING (true);
CREATE POLICY read_all ON delimitations FOR SELECT USING (true);
CREATE POLICY read_all ON wards FOR SELECT USING (true);
CREATE POLICY read_all ON localities FOR SELECT USING (true);
CREATE POLICY read_all ON categories FOR SELECT USING (true);

-- Staff (password_hash is never readable here)
GRANT SELECT (id,role,full_name,phone,email,is_active,created_at) ON users TO jnn_app;
GRANT SELECT ON parshad_terms, worker_profiles, worker_skills TO jnn_app;
GRANT UPDATE (is_available,max_open) ON worker_profiles TO jnn_app;
GRANT INSERT, DELETE ON worker_skills TO jnn_app;
CREATE POLICY p ON worker_profiles FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id) OR user_id=ctx_user());
CREATE POLICY u ON worker_profiles FOR UPDATE TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id)) WITH CHECK (ctx_admin() OR ctx_parshad_of(ward_id));
CREATE POLICY p ON users FOR SELECT TO jnn_app USING (ctx_admin() OR id=ctx_user() OR EXISTS (SELECT FROM worker_profiles w WHERE w.user_id=users.id AND ctx_parshad_of(w.ward_id)));
CREATE POLICY p ON parshad_terms FOR SELECT TO jnn_app USING (ctx_role() IS NOT NULL);
CREATE POLICY p ON worker_skills TO jnn_app
  USING (EXISTS (SELECT FROM worker_profiles w WHERE w.user_id=worker_skills.user_id AND (ctx_admin() OR ctx_parshad_of(w.ward_id))))
  WITH CHECK (EXISTS (SELECT FROM worker_profiles w WHERE w.user_id=worker_skills.user_id AND (ctx_admin() OR ctx_parshad_of(w.ward_id))));

-- Complaints: read only. Every change goes through a function.
GRANT SELECT ON tickets, ticket_events, attachments, ticket_transfers TO jnn_app;
GRANT SELECT (id,ticket_id,created_at,auto_close_at,decision,decided_at,rating,feedback) ON approval_requests TO jnn_app;
GRANT INSERT (ticket_id,kind,object_key,mime_type,size_bytes,location,uploaded_by) ON attachments TO jnn_app;
CREATE POLICY p ON tickets FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id) OR (ctx_role()='WORKER' AND worker_id=ctx_user()));
CREATE POLICY p ON ticket_events FOR SELECT TO jnn_app USING (EXISTS (SELECT FROM tickets t WHERE t.id=ticket_id));
CREATE POLICY p ON attachments FOR SELECT TO jnn_app USING (EXISTS (SELECT FROM tickets t WHERE t.id=ticket_id));
CREATE POLICY i ON attachments FOR INSERT TO jnn_app WITH CHECK (uploaded_by=ctx_user() AND kind IN ('BEFORE','AFTER') AND EXISTS (SELECT FROM tickets t WHERE t.id=ticket_id AND t.worker_id=ctx_user()));
CREATE POLICY p ON approval_requests FOR SELECT TO jnn_app USING (EXISTS (SELECT FROM tickets t WHERE t.id=ticket_id));
CREATE POLICY p ON ticket_transfers FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(from_ward_id));

-- Citizens: Parshad sees people in own directory or with a ticket in own ward. Workers see nobody.
GRANT SELECT ON citizens, directory_entries TO jnn_app;
CREATE POLICY p ON directory_entries FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id));
CREATE POLICY p ON citizens FOR SELECT TO jnn_app USING (ctx_admin() OR (ctx_role()='PARSHAD' AND (
  EXISTS (SELECT FROM directory_entries d WHERE d.citizen_id=citizens.id AND ctx_parshad_of(d.ward_id))
  OR EXISTS (SELECT FROM tickets t WHERE t.citizen_id=citizens.id AND ctx_parshad_of(t.ward_id)))));

-- Calls, audit, goals
GRANT SELECT ON ai_calls, audit_log, ward_goals TO jnn_app;
GRANT INSERT, UPDATE ON ward_goals TO jnn_app;
CREATE POLICY p ON ai_calls FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id));
CREATE POLICY p ON audit_log FOR SELECT TO jnn_app USING (ctx_admin());
CREATE POLICY p ON ward_goals FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id));
CREATE POLICY w ON ward_goals TO jnn_app USING (ctx_admin()) WITH CHECK (ctx_admin());

-- Ward events and surveys
GRANT SELECT, INSERT, UPDATE, DELETE ON ward_events TO jnn_app;
GRANT SELECT ON ward_events TO jnn_public;
CREATE POLICY pub ON ward_events FOR SELECT TO jnn_public USING (is_published);
CREATE POLICY p ON ward_events TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id))
  WITH CHECK (ctx_admin() OR (ctx_parshad_of(ward_id) AND created_by=ctx_user() AND NOT is_featured));
GRANT SELECT, INSERT, UPDATE ON surveys TO jnn_app;
GRANT SELECT ON survey_responses TO jnn_app;
GRANT SELECT ON surveys TO jnn_public;
GRANT INSERT (survey_id,ward_id,answers) ON survey_responses TO jnn_public;
CREATE POLICY pub ON surveys FOR SELECT TO jnn_public USING (now() BETWEEN opens_at AND closes_at);
CREATE POLICY p ON surveys TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id)) WITH CHECK (ctx_admin() OR ctx_parshad_of(ward_id));
CREATE POLICY pub ON survey_responses FOR INSERT TO jnn_public WITH CHECK (EXISTS (
  SELECT FROM surveys s JOIN wards w ON w.id=survey_responses.ward_id WHERE s.id=survey_id AND (s.ward_id IS NULL OR s.ward_id=w.id) AND (s.zone_id IS NULL OR s.zone_id=w.zone_id)));
CREATE POLICY p ON survey_responses FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id));

-- Chat: only members of a thread
GRANT SELECT ON message_threads, thread_members, messages TO jnn_app;
GRANT INSERT (thread_id,sender_id,body,voice_object_key) ON messages TO jnn_app;
CREATE POLICY p ON thread_members FOR SELECT TO jnn_app USING (user_id=ctx_user());
CREATE POLICY p ON message_threads FOR SELECT TO jnn_app USING (EXISTS (SELECT FROM thread_members m WHERE m.thread_id=message_threads.id AND m.user_id=ctx_user()));
CREATE POLICY p ON messages FOR SELECT TO jnn_app USING (EXISTS (SELECT FROM thread_members m WHERE m.thread_id=messages.thread_id AND m.user_id=ctx_user()));
CREATE POLICY i ON messages FOR INSERT TO jnn_app WITH CHECK (sender_id=ctx_user() AND EXISTS (SELECT FROM thread_members m WHERE m.thread_id=messages.thread_id AND m.user_id=ctx_user()));

-- Message sender job: the outbox only
GRANT SELECT, UPDATE (attempts,sent_at,last_error,send_after) ON notifications TO jnn_jobs;
CREATE POLICY p ON notifications FOR SELECT TO jnn_jobs USING (true);
CREATE POLICY u ON notifications FOR UPDATE TO jnn_jobs USING (true) WITH CHECK (true);

-- NOT opened yet. Nobody can reach these until their ticket adds narrow functions:
-- refresh_sessions, otp_challenges, consents, erasure_requests, retention_policies,
-- sla_policies, working_hours, holidays; also user/Parshad creation, thread creation,
-- guest photo records, AI call records, and phone lookup for the message sender.
