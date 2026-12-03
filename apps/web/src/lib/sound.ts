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

/** The microphone and the loudspeaker of one call. */
export class CallSound {
  private context = new AudioContext();
  private stream: MediaStream | null = null;
  private waiting = new Set<AudioBufferSourceNode>();
  private next = 0;
  private ended = false;
  muted = false;

  /** `heard` gets every 40 ms of sound. `speaking` says when Neha starts and stops. */
  async start(heard: (sound: Int16Array) => void): Promise<void> {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
    if (this.ended) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    this.stream = stream;
    await this.context.audioWorklet.addModule("/mic.js");
    if (this.ended) return;
    const mic = new AudioWorkletNode(this.context, "mic", { numberOfOutputs: 0 });
    mic.port.onmessage = (e: MessageEvent<Int16Array>) => { if (!this.muted && !this.ended) heard(e.data); };
    this.context.createMediaStreamSource(stream).connect(mic);
  }

  play(bytes: ArrayBuffer, speaking: (now: boolean) => void): void {
    const numbers = toNumbers(bytes);
    if (this.ended || !numbers.length) return;
    const buffer = this.context.createBuffer(1, numbers.length, RATE);
    buffer.copyToChannel(numbers, 0);
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.context.destination);
    this.next = Math.max(this.next, this.context.currentTime + 0.05);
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
    void this.context.close();
  }
}
