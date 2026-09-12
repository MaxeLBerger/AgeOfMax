/** Original procedural score and effects. No network, asset or autoplay dependency. */
export class SoundEngine {
  private static shared?: SoundEngine;
  static get(): SoundEngine { return this.shared ??= new SoundEngine(); }
  private context?: AudioContext;
  private noise?: AudioBuffer;
  private limiter?: DynamicsCompressorNode;
  private readonly voices = new Map<AudioScheduledSourceNode, { bus: AudioNode; envelope: GainNode; dispose: () => void }>();
  private readonly maxVoices = 64;
  private readonly maxBusVoices = 48;

  private constructor() {
    const unlock = () => {
      const context = this.getContext();
      if (!context || document.hidden || context.state === 'running' || context.state === 'closed') return;
      // Keep this singleton gesture hook: the browser may suspend audio again after its first unlock.
      void context.resume().catch(() => { /* Retry only on a later deliberate gesture. */ });
    };
    // Native controls stop bubbling before Phaser; audio still needs their deliberate gesture.
    window.addEventListener('pointerdown', unlock, true);
    window.addEventListener('keydown', unlock, true);
    document.addEventListener('visibilitychange', () => {
      const context = this.context;
      if (!context || context.state === 'closed') return;
      if (document.hidden) {
        for (const voice of [...this.voices.values()]) voice.dispose();
        void context.suspend().catch(() => {});
      } else {
        void context.resume().catch(() => {});
      }
    });
  }

  getContext(): AudioContext | undefined {
    if (this.context) return this.context;
    if (!window.AudioContext) return undefined;
    try {
      this.context = new AudioContext();
      this.limiter = this.context.createDynamicsCompressor();
      this.limiter.threshold.value = -12;
      this.limiter.knee.value = 12;
      this.limiter.ratio.value = 4;
      this.limiter.attack.value = 0.004;
      this.limiter.release.value = 0.18;
      this.limiter.connect(this.context.destination);
      this.noise = this.context.createBuffer(1, this.context.sampleRate, this.context.sampleRate);
      const data = this.noise.getChannelData(0);
      let seed = 71323;
      for (let i = 0; i < data.length; i++) { seed = (seed * 16807) % 2147483647; data[i] = seed / 1073741823.5 - 1; }
    } catch { return undefined; }
    return this.context;
  }

  bus(volume: number): GainNode | undefined {
    const context = this.getContext(); if (!context) return;
    const gain = context.createGain();
    gain.gain.value = Math.max(0, Math.min(1, Number.isFinite(volume) ? volume : 0));
    gain.connect(this.limiter ?? context.destination);
    return gain;
  }

  setVolume(bus: GainNode, volume: number): void {
    const time = bus.context.currentTime;
    bus.gain.cancelScheduledValues(time);
    bus.gain.setValueAtTime(bus.gain.value, time);
    bus.gain.linearRampToValueAtTime(Math.max(0, Math.min(1, volume)), time + 0.025);
  }

  /** Fade active tails on pause; retain the bus so the next deliberate action can use it. */
  stopBus(bus: AudioNode): void {
    const now = bus.context.currentTime;
    for (const [source, voice] of this.voices) {
      if (voice.bus !== bus) continue;
      voice.envelope.gain.cancelScheduledValues(now);
      voice.envelope.gain.setValueAtTime(voice.envelope.gain.value, now);
      voice.envelope.gain.linearRampToValueAtTime(0, now + 0.02);
      try { source.stop(now + 0.025); } catch { voice.dispose(); }
    }
  }

  releaseBus(bus: AudioNode): void {
    for (const voice of [...this.voices.values()]) if (voice.bus === bus) voice.dispose();
    bus.disconnect();
  }

  private canSchedule(bus: AudioNode, duration: number, volume: number, delay: number): boolean {
    return this.context?.state === 'running' && !document.hidden
      && Number.isFinite(duration) && duration > 0 && duration <= 12
      && Number.isFinite(volume) && volume > 0 && Number.isFinite(delay) && delay >= 0 && delay <= 4
      && this.voices.size < this.maxVoices
      && [...this.voices.values()].filter(voice => voice.bus === bus).length < this.maxBusVoices;
  }

  private own(source: AudioScheduledSourceNode, bus: AudioNode, envelope: GainNode, extras: AudioNode[] = []): void {
    const dispose = () => {
      if (!this.voices.delete(source)) return;
      source.onended = null;
      try { source.stop(); } catch { /* An already ended source only needs disconnection. */ }
      source.disconnect(); envelope.disconnect();
      for (const node of extras) node.disconnect();
    };
    this.voices.set(source, { bus, envelope, dispose });
    source.onended = dispose;
  }

  tone(bus: AudioNode, frequency: number, duration: number, volume: number, type: OscillatorType = 'sine', delay = 0, endFrequency?: number): void {
    const context = this.getContext();
    if (!context || !this.canSchedule(bus, duration, volume, delay) || !Number.isFinite(frequency) || frequency <= 0) return;
    const time = context.currentTime + delay;
    const source = context.createOscillator(); source.type = type; source.frequency.setValueAtTime(frequency, time);
    if (endFrequency && Number.isFinite(endFrequency)) source.frequency.exponentialRampToValueAtTime(Math.max(1, endFrequency), time + duration);
    const envelope = context.createGain(); envelope.gain.setValueAtTime(0, time);
    envelope.gain.linearRampToValueAtTime(volume, time + Math.min(0.018, duration / 6));
    envelope.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    source.connect(envelope); envelope.connect(bus); this.own(source, bus, envelope);
    source.start(time); source.stop(time + duration + 0.03);
  }

  hiss(bus: AudioNode, duration: number, volume: number, frequency: number, delay = 0): void {
    const context = this.getContext();
    if (!context || !this.noise || !this.canSchedule(bus, duration, volume, delay) || !Number.isFinite(frequency) || frequency <= 0) return;
    const source = context.createBufferSource(); source.buffer = this.noise;
    const filter = context.createBiquadFilter(); filter.type = 'lowpass'; filter.frequency.value = frequency;
    const envelope = context.createGain(); const time = context.currentTime + delay;
    // A short onset avoids a discontinuity when a noisy impact starts between samples.
    envelope.gain.setValueAtTime(0, time);
    envelope.gain.linearRampToValueAtTime(volume, time + Math.min(0.004, duration / 6));
    envelope.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    source.connect(filter); filter.connect(envelope); envelope.connect(bus); this.own(source, bus, envelope, [filter]);
    source.start(time); source.stop(time + duration);
  }
}
