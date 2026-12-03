// Runs beside the page: turns microphone sound into 16,000 numbers each second for Neha.
const RATE = 16000;
const SIZE = 640; // 40 ms

class Mic extends AudioWorkletProcessor {
  constructor() {
    super();
    this.out = new Int16Array(SIZE);
    this.filled = 0;
    this.sum = 0; // numbers collected for the next output number
    this.count = 0;
    this.at = 0;
  }

  process(inputs) {
    const sound = inputs[0]?.[0];
    if (!sound) return true;
    for (const number of sound) {
      this.sum += number;
      this.count += 1;
      this.at += RATE;
      if (this.at < sampleRate) continue;
      this.at -= sampleRate;
      const value = Math.max(-1, Math.min(1, this.sum / this.count));
      this.sum = 0;
      this.count = 0;
      this.out[this.filled] = value * 32767;
      this.filled += 1;
      if (this.filled === SIZE) {
        this.port.postMessage(this.out.slice());
        this.filled = 0;
      }
    }
    return true;
  }
}

registerProcessor("mic", Mic);
