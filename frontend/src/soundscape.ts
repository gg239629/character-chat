import { reactive } from 'vue';

export const sounds = [
  { label: '窗边细雨', icon: 'rain' },
  { label: '远岸潮声', icon: 'water' },
  { label: '林间晚风', icon: 'wind' },
] as const;

export const player = reactive({ scene: 0, playing: false, volume: 32, timer: 0, until: 0, error: '' });
let context: AudioContext | undefined;
let master: GainNode | undefined;
let fade: GainNode | undefined;
let timeout: ReturnType<typeof setTimeout> | undefined;
let layers: AudioScheduledSourceNode[] = [];

function layer(ctx: AudioContext, type: BiquadFilterType, hz: number, level: number, period: number) {
  const buffer = ctx.createBuffer(2, Math.floor(ctx.sampleRate * 6), ctx.sampleRate);
  for (let i = 0; i < 2; i++) {
    const data = buffer.getChannelData(i);
    for (let j = 0; j < data.length; j++) data[j] = 2 * Math.random() - 1;
  }
  // Scatter short, differently pitched drops across the stereo rain bed.
  if (player.scene === 0 && type === 'bandpass') {
    const length = Math.round(ctx.sampleRate * 0.04);
    for (let drop = 0; drop < 165; drop++) {
      const start = Math.floor(Math.random() * (buffer.length - length));
      const freq = 1100 + Math.random() * 2400;
      const data = buffer.getChannelData(drop % 2);
      for (let i = 0; i < length; i++) {
        const s = i / ctx.sampleRate;
        data[start + i] += 0.7 * Math.exp(-135 * s) * Math.sin(2 * Math.PI * freq * s);
      }
    }
  }
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  source.loop = true;
  const filter = ctx.createBiquadFilter();
  filter.type = type;
  filter.frequency.value = hz;
  filter.Q.value = 0.55;
  const mix = ctx.createGain();
  mix.gain.value = level;
  const tide = ctx.createOscillator();
  tide.frequency.value = 1 / period;
  const depth = ctx.createGain();
  depth.gain.value = level * (player.scene === 0 ? 0.14 : 0.72);
  tide.connect(depth).connect(mix.gain);
  source.connect(filter).connect(mix).connect(master!);
  layers.push(source, tide);
  tide.start();
  source.start();
}

export function setVolume(value: number) {
  player.volume = value;
  if (master && context) master.gain.setTargetAtTime(value / 100, context.currentTime, 0.06);
}

export function setTimer(minutes: number) {
  clearTimeout(timeout);
  player.timer = minutes;
  player.until = 0;
  if (!context || !fade || !player.playing) return;
  const now = context.currentTime;
  fade.gain.cancelScheduledValues(now);
  fade.gain.setValueAtTime(1, now);
  if (!minutes) return;
  player.until = Date.now() + minutes * 60000;
  fade.gain.setValueAtTime(1, now + minutes * 60 - 3);
  fade.gain.linearRampToValueAtTime(0, now + minutes * 60);
  timeout = setTimeout(stopSound, minutes * 60000);
}

export function stopSound() {
  clearTimeout(timeout);
  for (const node of layers) node.stop();
  layers = [];
  master?.disconnect();
  fade?.disconnect();
  master = fade = undefined;
  player.playing = false;
  player.until = 0;
  if (context) void context.close().catch(() => {});
  context = undefined;
}

export async function playSound(scene: number) {
  stopSound();
  player.error = '';
  player.scene = scene;
  try {
    const ctx = context = new AudioContext();
    await ctx.resume();
    if (ctx !== context) return;
    master = ctx.createGain();
    fade = ctx.createGain();
    master.gain.value = 0;
    master.connect(fade).connect(ctx.destination);
    if (scene === 0) {
      layer(ctx, 'bandpass', 2300, 0.37, 8);
      layer(ctx, 'lowpass', 520, 0.85, 13);
    } else if (scene === 1) {
      layer(ctx, 'lowpass', 370, 1.3, 9);
      layer(ctx, 'bandpass', 1350, 0.26, 8.5);
    } else {
      layer(ctx, 'bandpass', 230, 0.83, 16);
      layer(ctx, 'bandpass', 660, 0.28, 6);
    }
    player.playing = true;
    setVolume(player.volume);
    setTimer(player.timer);
  } catch {
    stopSound();
    player.error = '播放失败，请检查浏览器的声音权限。';
  }
}

window.addEventListener('pagehide', stopSound);
