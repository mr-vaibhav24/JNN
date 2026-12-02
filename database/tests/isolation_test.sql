-- Proves ward isolation and the complaint journey. Uses TEST DATA and rolls it back.
\set ON_ERROR_STOP on
\set QUIET on
BEGIN;
SET LOCAL search_path = jnn, public;
CREATE TEMP TABLE results(name text) ON COMMIT DROP;
GRANT INSERT, SELECT ON results TO PUBLIC;
CREATE FUNCTION pg_temp.ok(c boolean, n text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN IF c IS DISTINCT FROM true THEN RAISE EXCEPTION 'FAILED: %', n; END IF; INSERT INTO results VALUES (n); END $$;
-- Passes only if the command fails AND the error text matches.
CREATE FUNCTION pg_temp.denied(q text, want text, n text) RETURNS void LANGUAGE plpgsql AS $$
DECLARE e text;
BEGIN
  BEGIN EXECUTE q; EXCEPTION WHEN OTHERS THEN e := SQLERRM; END;
  PERFORM pg_temp.ok(e ILIKE '%'||want||'%', n||' [got: '||coalesce(e,'it was allowed')||']');
END $$;
CREATE FUNCTION pg_temp.be(u text) RETURNS void LANGUAGE sql AS $$ SELECT set_config('app.user_id', u, true) $$;
GRANT USAGE ON SCHEMA jnn TO PUBLIC;

-- ===== TEST DATA =====
INSERT INTO zones VALUES (1,'T1','TEST zone',NULL);
INSERT INTO delimitations(name,valid_during) VALUES ('TEST old','[2000-01-01,2020-01-01)'),('TEST now','[2020-01-01,)');
INSERT INTO wards(delimitation_id,ward_no,zone_id,name,boundary)
  SELECT d.id,w.n,1,'TEST',ST_Multi(ST_MakeEnvelope(75+w.n*0.001,26,75+w.n*0.001+0.001,27,4326))
  FROM delimitations d, (VALUES (44),(72)) w(n) WHERE d.name LIKE 'TEST%';
SELECT w.id w44 FROM wards w JOIN delimitations d ON d.id=delimitation_id WHERE d.name='TEST now' AND ward_no=44 \gset
SELECT w.id w72 FROM wards w JOIN delimitations d ON d.id=delimitation_id WHERE d.name='TEST now' AND ward_no=72 \gset
SELECT w.id wold FROM wards w JOIN delimitations d ON d.id=delimitation_id WHERE d.name='TEST old' AND ward_no=72 \gset
\set adm 00000000-0000-0000-0000-000000000001
\set p44 00000000-0000-0000-0000-000000000044
\set p72 00000000-0000-0000-0000-000000000072
\set w1  00000000-0000-0000-0000-00000000000a
\set w2  00000000-0000-0000-0000-00000000000b
\set w3  00000000-0000-0000-0000-00000000000c
INSERT INTO users(id,role,full_name,phone) VALUES (:'adm','NIGAM_ADMIN','T','t1'),(:'p44','PARSHAD','T','t2'),(:'p72','PARSHAD','T','t3'),
  (:'w1','WORKER','T','t4'),(:'w2','WORKER','T','t5'),(:'w3','WORKER','T','t6');
INSERT INTO parshad_terms(user_id,ward_id,during) VALUES (:'p44',:w44,'[2026-01-01,)'),(:'p72',:w72,'[2026-01-01,)');
INSERT INTO worker_profiles(user_id,ward_id) VALUES (:'w1',:w72),(:'w2',:w72),(:'w3',:w44);
INSERT INTO categories(level,code,name_en,name_hi) VALUES (1,'TLIGHT','Light','Light'),(1,'TROAD','Road','Road');
SELECT id cat FROM categories WHERE code='TLIGHT' \gset
SELECT id road FROM categories WHERE code='TROAD' \gset
INSERT INTO worker_skills VALUES (:'w1',:cat),(:'w2',:cat),(:'w3',:cat);
INSERT INTO sla_policies(category_id,priority,reminder1_min,reminder2_min,escalate_min,round_the_clock) VALUES (:cat,'MEDIUM',720,1440,2160,true),(:road,'MEDIUM',720,1440,2160,false);
INSERT INTO working_hours SELECT d,'09:00','18:00' FROM generate_series(1,6) d;  -- Sunday closed

-- ===== Guest =====
SET LOCAL ROLE jnn_public;
SELECT pg_temp.ok(find_ward(ST_SetSRID(ST_Point(75.0725,26.5),4326))=:w72,'GPS point finds the current ward');
SELECT submit_complaint('00000000-0000-0000-0000-0000000000f1','A','x','hA',:w72,:cat,NULL,NULL,'d','c','addr',NULL,NULL,'WEB_GUEST','MEDIUM',true,'v1','hi') c1 \gset
SELECT submit_complaint('00000000-0000-0000-0000-0000000000f2','B','x','hB',:w72,:cat,NULL,NULL,'d','c','addr',NULL,NULL,'WEB_GUEST','MEDIUM',false,'v1','hi') c2 \gset
SELECT submit_complaint('00000000-0000-0000-0000-0000000000f3','C','x','hC',:w44,:cat,NULL,NULL,'d','c','addr',NULL,NULL,'WEB_GUEST','MEDIUM',true,'v1','hi') c3 \gset
SELECT submit_complaint('00000000-0000-0000-0000-0000000000f4','D','x','hD',:w44,:road,NULL,NULL,'d','c','addr',NULL,NULL,'WEB_GUEST','MEDIUM',false,'v1','hi') c4 \gset
SELECT pg_temp.ok(submit_complaint('00000000-0000-0000-0000-0000000000f1','A','x','hA',:w72,:cat,NULL,NULL,'d','c','addr',NULL,NULL,'WEB_GUEST','MEDIUM',true,'v1','hi')=:'c1','Submitting twice makes one ticket');
SELECT pg_temp.denied(format('SELECT jnn.submit_complaint(gen_random_uuid(),''A'',''x'',''hA'',%s,%s,NULL,NULL,''d'',''c'',''a'',NULL,NULL,''WEB_GUEST'',''MEDIUM'',false,''v1'',''hi'')',:wold,:cat),'ward is not current','Old ward is refused');
SELECT pg_temp.denied('SELECT * FROM jnn.tickets','permission denied','Guest cannot read tickets');
SELECT pg_temp.denied('SELECT * FROM jnn.citizens','permission denied','Guest cannot read citizens');
SELECT pg_temp.denied('SELECT jnn.run_sla()','permission denied','Guest cannot run background jobs');
SELECT pg_temp.denied('SELECT jnn._auto_assign(gen_random_uuid())','permission denied','Guest cannot call internal helpers');
SELECT pg_temp.ok((SELECT status='TODO' FROM track_ticket(:'c1')),'Guest can track a ticket');
RESET ROLE;
SELECT id t1, worker_id tw1 FROM tickets WHERE ticket_code=:'c1' \gset
SELECT id t2 FROM tickets WHERE ticket_code=:'c2' \gset
SELECT id t3 FROM tickets WHERE ticket_code=:'c3' \gset
SELECT id t4 FROM tickets WHERE ticket_code=:'c4' \gset
SELECT pg_temp.ok((SELECT count(DISTINCT worker_id)=2 FROM tickets WHERE ward_id=:w72),'Work is shared between workers');
SELECT pg_temp.ok((SELECT needs_worker AND worker_id IS NULL FROM tickets WHERE id=:'t4'),'No matching worker raises a flag');
SELECT pg_temp.ok(EXISTS(SELECT FROM notifications WHERE ticket_id=:'t4' AND template='NO_WORKER_AVAILABLE' AND user_id=:'p44'),'No matching worker alerts the Parshad');
SELECT pg_temp.ok(add_working_minutes('2026-12-05 17:00+05:30',120)='2026-12-07 10:00+05:30','Saturday evening work skips Sunday');
INSERT INTO ai_calls(ticket_id,ward_id,direction,channel) VALUES (:'t1',:w72,'INBOUND','PSTN'),(:'t3',:w44,'INBOUND','PSTN'),(NULL,NULL,'INBOUND','PSTN');

-- ===== Parshad isolation =====
SET LOCAL ROLE jnn_app;
SELECT pg_temp.be('');
SELECT pg_temp.ok((SELECT count(*)=0 FROM tickets),'No user set: zero tickets');
SELECT pg_temp.ok((SELECT count(*)=0 FROM citizens),'No user set: zero citizens');
SELECT pg_temp.be(:'p72');
SELECT pg_temp.ok((SELECT count(*)=2 AND bool_and(ward_id=:w72) FROM tickets),'Parshad 72 sees only ward 72 tickets');
SELECT pg_temp.ok((SELECT count(*)=0 FROM tickets WHERE ward_id=:w44),'Parshad 72 asking for ward 44 gets zero');
SELECT pg_temp.ok((SELECT count(*)=1 FROM directory_entries),'Directory has only consenting ward 72 people');
SELECT pg_temp.ok((SELECT count(*)=2 FROM citizens),'Parshad 72 sees only ward 72 citizens');
SELECT pg_temp.ok((SELECT count(*)=1 FROM ai_calls),'Parshad 72 sees only ward 72 calls');
SELECT pg_temp.ok((SELECT count(*)=0 FROM ticket_events WHERE ticket_id=:'t3'),'Parshad 72 cannot see ward 44 history');
SELECT pg_temp.ok((SELECT count(*)=0 FROM worker_profiles WHERE ward_id=:w44),'Parshad 72 cannot see ward 44 workers');
SELECT pg_temp.ok((SELECT count(*)=0 FROM audit_log),'Parshad cannot read the audit log');
SELECT pg_temp.denied('UPDATE jnn.tickets SET status=''CLOSED''','permission denied','Parshad cannot edit tickets directly');
SELECT pg_temp.denied('DELETE FROM jnn.tickets','permission denied','Parshad cannot delete tickets');
SELECT pg_temp.denied('SELECT password_hash FROM jnn.users','permission denied','Passwords cannot be read');
SELECT pg_temp.denied('SELECT token_hash FROM jnn.approval_requests','permission denied','Approval tokens cannot be read');
SELECT pg_temp.denied(format('SELECT jnn.reassign_worker(%L,%L,''x'')',:'t3',:'w3'),'not allowed','Parshad 72 cannot reassign ward 44 work');
SELECT pg_temp.denied(format('SELECT jnn.reassign_worker(%L,%L,''x'')',:'t1',:'w3'),'not in this ward','Worker from another ward is refused');
SELECT pg_temp.denied(format('SELECT jnn.admin_close(%L,''x'')',:'t1'),'admin and reason','Parshad cannot close a ticket');
SELECT pg_temp.denied(format('INSERT INTO jnn.ward_events(ward_id,created_by,title,description,event_date) VALUES (%s,%L,''x'',''x'',now())',:w44,:'p72'),'row-level security','Parshad 72 cannot post for ward 44');
SELECT pg_temp.be(:'adm');
SELECT pg_temp.ok((SELECT count(*)=4 FROM tickets),'Nigam Admin sees every ward');

-- ===== Worker =====
SELECT pg_temp.be(:'tw1');
SELECT pg_temp.ok((SELECT count(*)=1 FROM tickets),'Worker sees only own tasks');
SELECT pg_temp.ok((SELECT count(*)=0 FROM citizens),'Worker cannot see citizens');
SELECT pg_temp.denied(format('SELECT jnn.worker_start(%L)',:'t2'),'not allowed','Worker cannot start another worker''s task');
SELECT pg_temp.denied(format('SELECT jnn.admin_close(%L,''x'')',:'t1'),'admin and reason','Worker cannot close own ticket');
SELECT worker_start(:'t1');
SELECT pg_temp.denied(format('SELECT jnn.worker_finish(%L,''tok1'')',:'t1'),'after photo','Finishing needs an after photo');
INSERT INTO attachments(ticket_id,kind,object_key,mime_type,size_bytes,location,uploaded_by) VALUES (:'t1','AFTER','k1','image/jpeg',9,ST_SetSRID(ST_Point(75.07,26.5),4326),:'tw1');
SELECT worker_finish(:'t1','tok1');

-- ===== Citizen decision =====
SELECT pg_temp.be('');
SET LOCAL ROLE jnn_public;
SELECT pg_temp.denied('SELECT jnn.citizen_decide(''wrong'',true,5::smallint,NULL)','invalid link','Wrong approval link is refused');
SELECT pg_temp.denied('SELECT jnn.citizen_decide(''tok1'',false,NULL,NULL)','reason needed','Rejecting needs a reason');
SELECT pg_temp.ok(citizen_decide('tok1',false,NULL,'still broken')='REOPENED','Citizen can reopen');
SELECT pg_temp.denied('SELECT jnn.citizen_decide(''tok1'',true,5::smallint,NULL)','already used','Link works only once');
SET LOCAL ROLE jnn_app;
SELECT pg_temp.be(:'tw1');
SELECT worker_start(:'t1');
SELECT pg_temp.denied(format('SELECT jnn.worker_finish(%L,''tok2'')',:'t1'),'after photo','Second repair needs a NEW photo');
INSERT INTO attachments(ticket_id,kind,object_key,mime_type,size_bytes,location,uploaded_by) VALUES (:'t1','AFTER','k2','image/jpeg',9,ST_SetSRID(ST_Point(75.07,26.5),4326),:'tw1');
SELECT worker_finish(:'t1','tok2');
RESET ROLE;
UPDATE approval_requests SET auto_close_at=now()-interval '1 minute', remind_at=now()-interval '2 days' WHERE token_hash='tok2';
SET LOCAL ROLE jnn_jobs;
SELECT pg_temp.ok(run_auto_close()=1,'No reply after 72 hours: auto-close');
SELECT pg_temp.ok(run_auto_close()=0,'Auto-close runs once only');
SET LOCAL ROLE jnn_public;
SELECT pg_temp.denied('SELECT jnn.citizen_decide(''tok2'',true,5::smallint,NULL)','already used','Auto-closed ticket cannot be re-approved');
SELECT pg_temp.ok(citizen_decide('tok2',false,NULL,'not fixed')='REOPENED','Auto-closed ticket can reopen within 7 days');

-- ===== Reminders and escalation =====
RESET ROLE;
UPDATE tickets SET reminder1_at=now(), reminder2_at=now(), escalate_at=now() WHERE id=:'t2';
SET LOCAL ROLE jnn_jobs;
SELECT run_sla(); SELECT run_sla(); SELECT run_sla();
RESET ROLE;
SELECT pg_temp.ok((SELECT reminder_count=2 AND escalation_level=1 FROM tickets WHERE id=:'t2'),'Two reminders, then Parshad');
UPDATE tickets SET nigam_at=now() WHERE id=:'t2';
SET LOCAL ROLE jnn_jobs;
SELECT run_sla();
SELECT pg_temp.ok(run_sla()=0,'Nothing is sent twice');
RESET ROLE;
SELECT pg_temp.ok((SELECT escalation_level=2 FROM tickets WHERE id=:'t2'),'Then Nagar Nigam');
SELECT pg_temp.ok((SELECT count(*)=4 FROM notifications WHERE ticket_id=:'t2' AND template IN ('REMINDER_1','REMINDER_2','ESCALATED','SLA_BREACHED')),'Exactly four delay alerts');

-- ===== Transfer, merge, admin close =====
SET LOCAL ROLE jnn_app;
SELECT pg_temp.be(:'p72');
SELECT request_transfer(:'t2',:w44,'wrong ward') tr \gset
SELECT pg_temp.denied(format('SELECT jnn.decide_transfer(%s,true)',:tr),'not allowed','Parshad cannot approve own transfer');
SELECT pg_temp.be(:'adm');
SELECT decide_transfer(:tr,true);
SELECT pg_temp.be(:'p72');
SELECT pg_temp.ok((SELECT count(*)=0 FROM tickets WHERE id=:'t2'),'Old Parshad loses access after transfer');
SELECT pg_temp.be(:'p44');
SELECT pg_temp.ok((SELECT worker_id=:'w3' AND ticket_code=:'c2' FROM tickets WHERE id=:'t2'),'New ward gets it; number is unchanged');
SELECT pg_temp.denied(format('SELECT jnn.merge_duplicate(%L,%L)',:'t4',:'t3'),'cannot merge','Different categories cannot merge');
SELECT merge_duplicate(:'t2',:'t3');
SELECT pg_temp.ok((SELECT status='DUPLICATE' FROM tickets WHERE id=:'t2'),'Duplicates can merge');
SELECT pg_temp.be(:'adm');
SELECT pg_temp.denied(format('SELECT jnn.admin_close(%L,'' '')',:'t3'),'admin and reason','Admin close needs a reason');
SELECT admin_close(:'t3','TEST');
SELECT pg_temp.ok((SELECT count(*)=1 FROM audit_log WHERE action='ADMIN_CLOSE'),'Admin close is audited');
SELECT pg_temp.denied('UPDATE jnn.audit_log SET action=''x''','permission denied','Audit log cannot be edited');

-- ===== Whole-database checks =====
RESET ROLE;
UPDATE users SET is_active=false WHERE id=:'p72';
SET LOCAL ROLE jnn_app;
SELECT pg_temp.be(:'p72');
SELECT pg_temp.ok((SELECT count(*)=0 FROM tickets),'Switched-off account sees nothing');
RESET ROLE;
SELECT pg_temp.ok(NOT EXISTS(SELECT FROM pg_class WHERE relnamespace='jnn'::regnamespace AND relkind='r' AND NOT (relrowsecurity AND relforcerowsecurity)),'Every table has forced RLS');
SELECT pg_temp.ok(NOT EXISTS(SELECT FROM pg_proc WHERE pronamespace='jnn'::regnamespace AND prosecdef AND proconfig IS NULL),'Every privileged function has a fixed search path');
\echo
SELECT count(*) AS passed_checks FROM results;
ROLLBACK;
\echo ALL TESTS PASSED
