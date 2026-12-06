const RATE = 16_000; // what Neha hears and speaks: 16-bit numbers

/** How loud a piece of sound is, from 0 to 1. */
export function loudness(sound: Int16Array): number {
  if (!sound.length) return 0;
  let sum = 0;
  for (const n of sound) sum += n * n;
  return Math.min(1, Math.sqrt(sum / sound.length) / 8000);
}

export function toNumbers(bytes: ArrayBuffer): Float32Array<ArrayBuffer> {
  const whole = new Int16Array(bytes, 0, Math.floor(bytes.byteLength / 2));
  return Float32Array.from(whole, (n) => n / 32768);
}

type Sounds = typeof AudioContext;

/** The browser's sound engine. Older iPhones call it webkitAudioContext; some browsers have none. */
export function soundEngine(place: object = globalThis): Sounds | null {
  const found = place as { AudioContext?: Sounds; webkitAudioContext?: Sounds };
  return found.AudioContext ?? found.webkitAudioContext ?? null;
}

/** The microphone and the loudspeaker of one call. Without a sound engine the caller types and reads. */
export class CallSound {
  private context: AudioContext | null;
  private stream: MediaStream | null = null;
  private waiting = new Set<AudioBufferSourceNode>();
  private next = 0;
  private ended = false;
  muted = false;

  constructor(engine: Sounds | null = soundEngine()) {
    this.context = engine ? new engine() : null;
  }

  get works(): boolean {
    return this.context !== null;
  }

  /** `heard` gets every 40 ms of sound. `speaking` says when Neha starts and stops. */
  async start(heard: (sound: Int16Array) => void): Promise<void> {
    const context = this.context;
    if (!context) throw new Error("no sound engine"); // the page says the microphone is off
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
    if (this.ended) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    this.stream = stream;
    await context.audioWorklet.addModule("/mic.js");
    if (this.ended) return;
    const mic = new AudioWorkletNode(context, "mic", { numberOfOutputs: 0 });
    mic.port.onmessage = (e: MessageEvent<Int16Array>) => { if (!this.muted && !this.ended) heard(e.data); };
    context.createMediaStreamSource(stream).connect(mic);
  }

  play(bytes: ArrayBuffer, speaking: (now: boolean) => void): void {
    const numbers = toNumbers(bytes);
    const context = this.context;
    if (this.ended || !numbers.length || !context) return; // without sound the words are still shown
    const buffer = context.createBuffer(1, numbers.length, RATE);
    buffer.copyToChannel(numbers, 0);
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);
    this.next = Math.max(this.next, context.currentTime + 0.05);
    source.start(this.next);
    this.next += buffer.duration;
    this.waiting.add(source);
    speaking(true);
    source.onended = () => {
      this.waiting.delete(source);
      if (!this.waiting.size) speaking(false);
    };
  }

  /** The caller interrupts Neha. */
  quiet(): void {
    for (const source of this.waiting) source.stop();
    this.next = 0;
  }

  close(): void {
    this.ended = true;
    this.quiet();
    this.stream?.getTracks().forEach((track) => track.stop());
    void this.context?.close();
  }
}

/** Pieces of microphone sound as one WAV file, as the speech server reads it. */
export function toWav(pieces: readonly Int16Array[]): Blob {
  const count = pieces.reduce((sum, p) => sum + p.length, 0);
  const head = new DataView(new ArrayBuffer(44));
  const text = (at: number, words: string) => { for (let i = 0; i < words.length; i += 1) head.setUint8(at + i, words.charCodeAt(i)); };
  text(0, "RIFF");
  head.setUint32(4, 36 + count * 2, true);
  text(8, "WAVE");
  text(12, "fmt ");
  head.setUint32(16, 16, true);
  head.setUint16(20, 1, true); // plain numbers
  head.setUint16(22, 1, true); // one channel
  head.setUint32(24, RATE, true);
  head.setUint32(28, RATE * 2, true);
  head.setUint16(32, 2, true);
  head.setUint16(34, 16, true);
  text(36, "data");
  head.setUint32(40, count * 2, true);
  return new Blob([head.buffer, ...pieces.map((p) => p.slice().buffer)], { type: "audio/wav" });
}
