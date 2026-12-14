let ctx: AudioContext | undefined;
export function tone(freq: number, duration: number, volume: number) {
  if (!volume || !window.AudioContext) return;
  ctx ??= new AudioContext();
  const o = ctx.createOscillator(),
    a = ctx.createGain(),
    now = ctx.currentTime;
  o.frequency.value = freq;
  a.gain.setValueAtTime(0.0001, now);
  a.gain.exponentialRampToValueAtTime((0.06 * volume) / 100, now + 0.05);
  a.gain.exponentialRampToValueAtTime(0.0001, now + duration);
  o.connect(a).connect(ctx.destination);
  o.start();
  o.stop(now + duration);
}
