"use client";

import { useEffect, useRef, useState } from "react";
import { Icon } from "@/components/icon";
import { Button } from "@/components/polaris/ui";
import { loadFile } from "@/lib/api";
import { useText } from "@/lib/browser";

export const MOST_SECONDS = 120;
/** What this browser records best: Chrome and Firefox make webm, Safari makes mp4. */
const KINDS = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];

export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

/** A voice note in the chat. The sound is fetched only when the person presses play. */
export function VoicePlayer({ id, seconds }: { id: number; seconds: number }) {
  const { t } = useText();
  const [address, setAddress] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => () => { if (address) URL.revokeObjectURL(address); }, [address]);
  if (address) return <audio controls autoPlay src={address} className="h-11 max-w-full" aria-label={`${t.voiceNote} ${clock(seconds)}`} />;
  return (
    <button type="button" className="flex min-h-11 items-center gap-2 font-medium underline-offset-2 hover:underline" disabled={failed}
      onClick={() => loadFile(`/staff/chat/messages/${id}/voice`).then((b) => setAddress(URL.createObjectURL(b)), () => setFailed(true))}>
      <Icon name="mic" size={18} />{t.voiceNote} {clock(seconds)}{failed ? ` · ${t.error_notfound}` : ""}
    </button>
  );
}

/** Records up to two minutes, then sends. Shows nothing where the browser cannot record. */
export function VoiceRecorder({ busy, onSend, onProblem }: { busy: boolean; onSend: (sound: Blob, seconds: number) => void; onProblem: (text: string) => void }) {
  const { t } = useText();
  const [seconds, setSeconds] = useState<number | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const keep = useRef(false);
  const [can, setCan] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setCan(typeof MediaRecorder !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia)), 0);
    return () => { clearTimeout(timer); keep.current = false; recorder.current?.stop(); };
  }, []);
  useEffect(() => {
    if (seconds === null) return;
    if (seconds >= MOST_SECONDS) { recorder.current?.stop(); return; }
    const tick = setTimeout(() => setSeconds((s) => (s === null ? null : s + 1)), 1000);
    return () => clearTimeout(tick);
  }, [seconds]);

  async function start() {
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
    } catch {
      onProblem(t.voiceNoMic);
      return;
    }
    const mimeType = KINDS.find((k) => MediaRecorder.isTypeSupported(k));
    const made = new MediaRecorder(stream, mimeType ? { mimeType, audioBitsPerSecond: 32_000 } : undefined);
    const parts: Blob[] = [];
    const began = Date.now();
    made.ondataavailable = (e) => { if (e.data.size) parts.push(e.data); };
    made.onstop = () => {
      stream.getTracks().forEach((track) => track.stop());
      recorder.current = null;
      setSeconds(null);
      const length = Math.min(MOST_SECONDS, Math.max(1, Math.round((Date.now() - began) / 1000)));
      if (keep.current && parts.length) onSend(new Blob(parts, { type: made.mimeType }), length);
    };
    recorder.current = made;
    keep.current = true;
    made.start(1000);
    setSeconds(0);
  }

  function stop(send: boolean) {
    keep.current = send;
    recorder.current?.stop();
  }

  if (!can) return null;
  if (seconds === null) {
    return (
      <Button aria-label={t.voiceRecord} title={t.voiceRecord} disabled={busy} onClick={() => void start()}>
        <span className="flex items-center gap-2"><Icon name="mic" size={18} />{t.voiceShort}</span>
      </Button>
    );
  }
  return (
    <div className="flex w-full flex-wrap items-center gap-2" role="group" aria-label={t.voiceRecord}>
      <span role="status" className="flex min-h-11 flex-1 items-center gap-2 text-sm font-medium text-[var(--delayed)]">
        <span className="size-2.5 animate-pulse rounded-full bg-current" aria-hidden="true" />{t.voiceRecording} {clock(seconds)} / {clock(MOST_SECONDS)}
      </span>
      <Button onClick={() => stop(false)}>{t.voiceCancel}</Button>
      <Button kind="primary" onClick={() => stop(true)}><span className="flex items-center gap-2"><Icon name="send" size={18} />{t.voiceSend}</span></Button>
    </div>
  );
}
