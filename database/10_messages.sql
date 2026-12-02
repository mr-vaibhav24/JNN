-- Staff chat (JNN-025), surveys (JNN-026) and daily export files (JNN-027).
\set ON_ERROR_STOP on
SET search_path = jnn, public;

-- ---------- staff chat ----------
-- DIRECT: two people. TICKET: the worker and Parshad of a complaint. NOTICE: one person writes, many read.
ALTER TABLE message_threads ADD COLUMN kind text NOT NULL DEFAULT 'DIRECT' CHECK (kind IN ('DIRECT','TICKET','NOTICE'));
ALTER TABLE message_threads ADD COLUMN created_by uuid REFERENCES users;
ALTER TABLE message_threads ADD COLUMN audience text CHECK (audience IN ('PARSHAD','WORKER','ALL'));
ALTER TABLE message_threads ADD COLUMN direct_key text UNIQUE;   -- two people have only one chat
ALTER TABLE message_threads ADD CHECK ((kind='NOTICE') = (audience IS NOT NULL));
ALTER TABLE message_threads ADD CHECK ((kind='TICKET') = (ticket_id IS NOT NULL));
CREATE UNIQUE INDEX one_chat_per_ticket ON message_threads (ticket_id);
ALTER TABLE thread_members ADD COLUMN read_to bigint NOT NULL DEFAULT 0;
ALTER TABLE messages ADD CHECK (length(body) BETWEEN 1 AND 4000);
CREATE INDEX ON thread_members (user_id);

-- Worked out fresh every time. So a person who is moved or removed loses the chat at once.
CREATE FUNCTION can_read_thread(p_thread uuid) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT coalesce((SELECT ctx_role() IS NOT NULL AND CASE t.kind
    WHEN 'DIRECT' THEN EXISTS (SELECT FROM thread_members m WHERE m.thread_id=t.id AND m.user_id=ctx_user())
    WHEN 'TICKET' THEN ctx_admin() OR EXISTS (SELECT FROM tickets k WHERE k.id=t.ticket_id
      AND (ctx_parshad_of(k.ward_id) OR (ctx_role()='WORKER' AND k.worker_id=ctx_user())))
    ELSE t.created_by=ctx_user() OR (t.audience IN ('ALL',ctx_role()::text) AND (t.ward_id IS NULL OR t.ward_id=ctx_ward())) END
  FROM message_threads t WHERE t.id=p_thread), false) $$;

DROP POLICY p ON message_threads;
DROP POLICY p ON messages;
DROP POLICY i ON messages;
DROP POLICY p ON thread_members;
CREATE POLICY p ON message_threads FOR SELECT TO jnn_app USING (can_read_thread(id));
CREATE POLICY p ON messages FOR SELECT TO jnn_app USING (can_read_thread(thread_id));
CREATE POLICY p ON thread_members FOR SELECT TO jnn_app USING (user_id=ctx_user() AND ctx_role() IS NOT NULL);
REVOKE INSERT (thread_id,sender_id,body,voice_object_key) ON messages FROM jnn_app;

-- Who may start a chat with whom. Workers and Parshads of other wards are never shown.
CREATE FUNCTION chat_people() RETURNS TABLE(id uuid, name text, role user_role, ward_no smallint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT u.id, u.full_name, u.role, w.ward_no FROM users u
  LEFT JOIN worker_profiles p ON p.user_id=u.id
  LEFT JOIN parshad_terms t ON t.user_id=u.id AND t.during @> today_ist()
  LEFT JOIN wards w ON w.id=coalesce(p.ward_id,t.ward_id)
  WHERE u.is_active AND u.id<>ctx_user() AND CASE
    WHEN ctx_admin() THEN u.role IN ('PARSHAD','WORKER','NIGAM_ADMIN')
    WHEN ctx_role()='PARSHAD' AND ctx_ward() IS NOT NULL THEN u.role='NIGAM_ADMIN' OR (u.role='WORKER' AND p.ward_id=ctx_ward())
    WHEN ctx_role()='WORKER' THEN u.role='PARSHAD' AND t.ward_id=ctx_ward()
    ELSE false END
  ORDER BY u.role, w.ward_no, u.full_name $$;

CREATE FUNCTION chat_open(p_user uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE k text := least(ctx_user()::text,p_user::text)||':'||greatest(ctx_user()::text,p_user::text); i uuid;
BEGIN
  IF NOT EXISTS (SELECT FROM chat_people() c WHERE c.id=p_user) THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO message_threads(title,kind,created_by,direct_key) VALUES ('','DIRECT',ctx_user(),k) ON CONFLICT (direct_key) DO NOTHING;
  SELECT id INTO i FROM message_threads WHERE direct_key=k;
  INSERT INTO thread_members(thread_id,user_id) VALUES (i,ctx_user()),(i,p_user) ON CONFLICT DO NOTHING;
  RETURN i;
END $$;

CREATE FUNCTION chat_open_ticket(p_ticket uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t tickets; i uuid;
BEGIN
  SELECT * INTO t FROM tickets WHERE id=p_ticket;
  IF NOT FOUND OR NOT (ctx_admin() OR ctx_parshad_of(t.ward_id) OR (ctx_role()='WORKER' AND t.worker_id=ctx_user())) THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.erased_at IS NOT NULL THEN RAISE EXCEPTION 'wrong status'; END IF;
  INSERT INTO message_threads(title,kind,created_by,ticket_id) VALUES (t.ticket_code,'TICKET',ctx_user(),t.id) ON CONFLICT (ticket_id) DO NOTHING;
  SELECT id INTO i FROM message_threads WHERE ticket_id=t.id;
  RETURN i;
END $$;

-- The signal holds ids only, never any words. "*" means everybody looks again.
CREATE FUNCTION chat_post(p_thread uuid, p_body text) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE t message_threads; i bigint; who text;
BEGIN
  SELECT * INTO t FROM message_threads WHERE id=p_thread;
  IF NOT FOUND OR NOT can_read_thread(p_thread) THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.kind='NOTICE' AND t.created_by<>ctx_user() THEN RAISE EXCEPTION 'not allowed'; END IF;
  IF t.kind='DIRECT' AND EXISTS (SELECT FROM thread_members m JOIN users u ON u.id=m.user_id WHERE m.thread_id=t.id AND NOT u.is_active)
    THEN RAISE EXCEPTION 'wrong status'; END IF;
  IF EXISTS (SELECT FROM tickets k WHERE k.id=t.ticket_id AND k.erased_at IS NOT NULL) THEN RAISE EXCEPTION 'wrong status'; END IF;
  INSERT INTO messages(thread_id,sender_id,body) VALUES (p_thread,ctx_user(),p_body) RETURNING id INTO i;
  IF t.kind='NOTICE' THEN who := '*';
  ELSIF t.kind='DIRECT' THEN SELECT string_agg(user_id::text,',') INTO who FROM thread_members WHERE thread_id=t.id;
  ELSE SELECT string_agg(x::text,',') INTO who FROM (
      SELECT k.worker_id FROM tickets k WHERE k.id=t.ticket_id
      UNION SELECT p.user_id FROM parshad_terms p JOIN tickets k ON k.ward_id=p.ward_id WHERE k.id=t.ticket_id AND p.during @> today_ist()
      UNION SELECT u.id FROM users u WHERE u.role IN ('NIGAM_ADMIN','DEV_ADMIN') AND u.is_active) q(x);
  END IF;
  PERFORM pg_notify('jnn_chat', p_thread||' '||left(who,7000));
  PERFORM chat_read(p_thread,i);
  RETURN i;
END $$;

CREATE FUNCTION chat_read(p_thread uuid, p_to bigint) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF NOT can_read_thread(p_thread) THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO thread_members(thread_id,user_id,read_to) VALUES (p_thread,ctx_user(),p_to)
    ON CONFLICT (thread_id,user_id) DO UPDATE SET read_to=greatest(thread_members.read_to,EXCLUDED.read_to);
END $$;

-- Admins write to Parshads, workers or all. A Parshad writes to the workers of the own ward.
CREATE FUNCTION chat_notice(p_title text, p_body text, p_audience text) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE i uuid;
BEGIN
  IF NOT ctx_admin() AND NOT (coalesce(ctx_role()='PARSHAD',false) AND ctx_ward() IS NOT NULL AND p_audience='WORKER') THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO message_threads(title,kind,audience,is_broadcast,created_by,ward_id)
    VALUES (p_title,'NOTICE',p_audience,true,ctx_user(),CASE WHEN ctx_admin() THEN NULL ELSE ctx_ward() END) RETURNING id INTO i;
  PERFORM chat_post(i,p_body);
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'NOTICE_SENT','thread',i::text);
  RETURN i;
END $$;

-- Admins see a complaint's chat only after they or somebody else opened it.
CREATE FUNCTION chat_threads() RETURNS TABLE(id uuid, kind text, title text, can_post boolean, last_at timestamptz, last_id bigint, unread bigint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT t.id, t.kind, CASE WHEN t.kind='DIRECT' THEN
      coalesce((SELECT u.full_name FROM thread_members x JOIN users u ON u.id=x.user_id WHERE x.thread_id=t.id AND x.user_id<>ctx_user() LIMIT 1),'') ELSE t.title END,
    t.kind<>'NOTICE' OR t.created_by=ctx_user(), l.created_at, l.id,
    (SELECT count(*) FROM messages g WHERE g.thread_id=t.id AND g.sender_id<>ctx_user() AND g.id>coalesce(m.read_to,0))
  FROM message_threads t JOIN LATERAL (SELECT g.id,g.created_at FROM messages g WHERE g.thread_id=t.id ORDER BY g.id DESC LIMIT 1) l ON true
  LEFT JOIN thread_members m ON m.thread_id=t.id AND m.user_id=ctx_user()
  WHERE can_read_thread(t.id) ORDER BY l.id DESC LIMIT 100 $$;

CREATE FUNCTION chat_messages(p_thread uuid, p_before bigint) RETURNS TABLE(id bigint, sender text, mine boolean, body text, at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT * FROM (SELECT g.id, u.full_name, g.sender_id=ctx_user(), g.body, g.created_at FROM messages g JOIN users u ON u.id=g.sender_id
    WHERE g.thread_id=p_thread AND can_read_thread(p_thread) AND (p_before IS NULL OR g.id<p_before) ORDER BY g.id DESC LIMIT 100) x ORDER BY 1 $$;

-- When a complaint's details are deleted, its chat is cleared too.
CREATE FUNCTION _clear_ticket_chat() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  UPDATE messages SET body='[removed]' WHERE thread_id IN (SELECT id FROM message_threads WHERE ticket_id=NEW.id);
  RETURN NULL;
END $$;
CREATE TRIGGER clear_ticket_chat AFTER UPDATE OF erased_at ON tickets FOR EACH ROW
  WHEN (NEW.erased_at IS NOT NULL AND OLD.erased_at IS NULL) EXECUTE FUNCTION _clear_ticket_chat();

-- ---------- surveys ----------
ALTER TABLE surveys ADD CHECK (slug ~ '^[a-z0-9-]{3,60}$');
ALTER TABLE surveys ADD COLUMN closed_at timestamptz;
REVOKE UPDATE ON surveys FROM jnn_app;                 -- questions cannot change after answers arrive
REVOKE INSERT (survey_id,ward_id,answers) ON survey_responses FROM jnn_public;
DROP POLICY pub ON survey_responses;
DROP POLICY p ON surveys;
DROP POLICY pub ON surveys;
CREATE POLICY pub ON surveys FOR SELECT TO jnn_public USING (closed_at IS NULL AND now() BETWEEN opens_at AND closes_at);
CREATE POLICY p ON surveys FOR SELECT TO jnn_app USING (ctx_admin() OR ctx_parshad_of(ward_id));
CREATE POLICY i ON surveys FOR INSERT TO jnn_app WITH CHECK (created_by=ctx_user() AND closed_at IS NULL AND (ctx_admin() OR ctx_parshad_of(ward_id)));

CREATE FUNCTION survey_close(p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  UPDATE surveys SET closed_at=now() WHERE id=p_id AND closed_at IS NULL AND (ctx_admin() OR ctx_parshad_of(ward_id));
  IF NOT FOUND THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO audit_log(actor_id,action,target_type,target_id) VALUES (ctx_user(),'SURVEY_CLOSED','survey',p_id::text);
END $$;

-- A name and phone are saved only if the person asks to join the contact list.
CREATE FUNCTION survey_answer(p_slug text, p_ward int, p_answers jsonb, p_name text, p_mobile_enc bytea, p_mobile_hash bytea,
  p_colony text, p_notice text, p_lang text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE s surveys; c uuid;
BEGIN
  SELECT * INTO s FROM surveys WHERE slug=p_slug AND closed_at IS NULL AND now() BETWEEN opens_at AND closes_at;
  IF NOT FOUND THEN RAISE EXCEPTION 'survey is closed'; END IF;
  IF NOT EXISTS (SELECT FROM wards w JOIN delimitations d ON d.id=w.delimitation_id WHERE w.id=p_ward AND d.valid_during @> today_ist()
    AND (s.ward_id IS NULL OR s.ward_id=w.id) AND (s.zone_id IS NULL OR s.zone_id=w.zone_id)) THEN RAISE EXCEPTION 'ward is not current'; END IF;
  IF p_mobile_hash IS NOT NULL THEN
    -- An unverified guest must not overwrite a name that is already stored.
    INSERT INTO citizens(full_name,mobile_enc,mobile_hash) VALUES (p_name,p_mobile_enc,p_mobile_hash)
      ON CONFLICT (mobile_hash) DO UPDATE SET mobile_hash=EXCLUDED.mobile_hash RETURNING id INTO c;
    INSERT INTO consents(citizen_id,purpose,notice_version,language,channel) VALUES (c,'SURVEY',p_notice,p_lang,'WEB_GUEST'),(c,'DIRECTORY',p_notice,p_lang,'WEB_GUEST');
    INSERT INTO directory_entries(citizen_id,ward_id,colony) VALUES (c,p_ward,p_colony) ON CONFLICT DO NOTHING;
  END IF;
  -- The same phone answers once; the newest answer counts.
  DELETE FROM survey_responses WHERE survey_id=s.id AND citizen_id=c;
  INSERT INTO survey_responses(survey_id,ward_id,citizen_id,answers) VALUES (s.id,p_ward,c,p_answers);
END $$;

-- ---------- daily export files ----------
CREATE TABLE export_files (
  object_key text PRIMARY KEY, kind text NOT NULL, day date NOT NULL, rows int NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(), UNIQUE (kind, day));
ALTER TABLE export_files OWNER TO jnn_owner;
ALTER TABLE export_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE export_files FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON export_files TO jnn_definer;
GRANT SELECT ON export_files TO jnn_app;
CREATE POLICY p ON export_files FOR SELECT TO jnn_app USING (ctx_admin());

-- No name, phone, address or description of a citizen.
CREATE FUNCTION export_tickets() RETURNS TABLE(ticket_code text, ward_no smallint, category text, status ticket_status, priority ticket_priority,
  colony text, worker text, reminders smallint, escalation smallint, reopened smallint, created_at timestamptz, deadline timestamptz, closed_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT t.ticket_code, w.ward_no, c.name_en, t.status, t.priority, t.colony, u.full_name, t.reminder_count, t.escalation_level, t.reopen_count,
    t.created_at, t.escalate_at, t.closed_at
  FROM tickets t JOIN wards w ON w.id=t.ward_id JOIN categories c ON c.id=t.category_id LEFT JOIN users u ON u.id=t.worker_id
  ORDER BY t.created_at DESC LIMIT 200000 $$;
CREATE FUNCTION export_saved(p_key text, p_kind text, p_rows int) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  IF p_key !~ '^exports/[a-z0-9-]+\.xlsx$' THEN RAISE EXCEPTION 'not allowed'; END IF;
  INSERT INTO export_files(object_key,kind,day,rows) VALUES (p_key,p_kind,today_ist(),p_rows)
    ON CONFLICT (object_key) DO UPDATE SET rows=EXCLUDED.rows, created_at=now();
  WITH old AS (DELETE FROM export_files WHERE day < today_ist()-30 RETURNING object_key)
  INSERT INTO files_to_delete(object_key) SELECT object_key FROM old ON CONFLICT DO NOTHING;
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('can_read_thread','chat_people','chat_open','chat_open_ticket','chat_post','chat_read','chat_notice','chat_threads','chat_messages',
      '_clear_ticket_chat','survey_close','survey_answer','export_tickets','export_saved') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION can_read_thread(uuid), chat_people(), chat_open(uuid), chat_open_ticket(uuid), chat_post(uuid,text), chat_read(uuid,bigint),
  chat_notice(text,text,text), chat_threads(), chat_messages(uuid,bigint), survey_close(uuid) TO jnn_app;
GRANT EXECUTE ON FUNCTION survey_answer(text,int,jsonb,text,bytea,bytea,text,text,text) TO jnn_public;
GRANT EXECUTE ON FUNCTION export_tickets(), export_saved(text,text,int) TO jnn_jobs;
