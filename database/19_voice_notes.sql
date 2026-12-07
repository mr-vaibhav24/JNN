-- Voice notes in staff chats (PRD 3.2): a short recording instead of typing.
-- The sound is in the photo store; the database keeps its name and length.
-- Only people who may read the chat can hear it. A deleted complaint's chat loses its sounds too.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

ALTER TABLE messages ADD COLUMN voice_seconds smallint CHECK (voice_seconds BETWEEN 1 AND 120);
ALTER TABLE messages ADD CONSTRAINT voice_name CHECK (voice_object_key ~ '^voice/[0-9a-f-]{36}\.(webm|m4a|ogg)$');
ALTER TABLE messages ADD CONSTRAINT voice_whole CHECK ((voice_object_key IS NULL) = (voice_seconds IS NULL));

CREATE FUNCTION chat_post_voice(p_thread uuid, p_key text, p_seconds int) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
DECLARE i bigint;
BEGIN
  i := chat_post(p_thread, '[voice note]');   -- the same checks and news as a written message
  UPDATE messages SET voice_object_key=p_key, voice_seconds=p_seconds WHERE id=i;
  RETURN i;
END $$;

CREATE FUNCTION chat_voice(p_message bigint) RETURNS text LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS
$$ SELECT g.voice_object_key FROM messages g WHERE g.id=p_message AND can_read_thread(g.thread_id) $$;

DROP FUNCTION chat_messages(uuid, bigint);
CREATE FUNCTION chat_messages(p_thread uuid, p_before bigint)
  RETURNS TABLE(id bigint, sender text, mine boolean, body text, at timestamptz, voice_seconds smallint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
  SELECT * FROM (SELECT g.id, u.full_name, g.sender_id=ctx_user(), g.body, g.created_at, g.voice_seconds FROM messages g JOIN users u ON u.id=g.sender_id
    WHERE g.thread_id=p_thread AND can_read_thread(p_thread) AND (p_before IS NULL OR g.id<p_before) ORDER BY g.id DESC LIMIT 100) x ORDER BY 1 $$;

CREATE OR REPLACE FUNCTION _clear_ticket_chat() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = jnn, public, pg_temp AS $$
BEGIN
  INSERT INTO files_to_delete(object_key) SELECT voice_object_key FROM messages
    WHERE thread_id IN (SELECT id FROM message_threads WHERE ticket_id=NEW.id) AND voice_object_key IS NOT NULL ON CONFLICT DO NOTHING;
  UPDATE messages SET body='[removed]', voice_object_key=NULL, voice_seconds=NULL
    WHERE thread_id IN (SELECT id FROM message_threads WHERE ticket_id=NEW.id);
  RETURN NULL;
END $$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT p.oid::regprocedure::text f FROM pg_proc p WHERE pronamespace='jnn'::regnamespace
    AND proname IN ('chat_post_voice','chat_voice','chat_messages','_clear_ticket_chat') LOOP
    EXECUTE 'ALTER FUNCTION '||r.f||' OWNER TO jnn_definer';
    EXECUTE 'REVOKE ALL ON FUNCTION '||r.f||' FROM PUBLIC';
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION chat_post_voice(uuid,text,int), chat_voice(bigint), chat_messages(uuid,bigint) TO jnn_app;
