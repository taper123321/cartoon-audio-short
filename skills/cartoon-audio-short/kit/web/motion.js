// Timing, cameras and acting helpers. Everything is a pure function of the frame number.
import { clamp } from './sdf.js';
export { clamp };
export const FPS = 30, lerp = (a, b, t) => Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * t) : a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); }, easeOut = (t) => 1 - (1 - clamp(t)) ** 3, easeIn = (t) => clamp(t) ** 3;
export const back = (t) => { t = clamp(t); const c = 1.4; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; };                 // overshoots, then lands
export const spring = (t) => t <= 0 ? 0 : 1 - Math.exp(-5 * t) * Math.cos(9 * t);                                                     // t in ~0..1.2
export const ramp = (f, a, b, e = smooth) => e((f - a) / Math.max(1e-6, b - a));                                                      // 0 before a, 1 after b
export const pulse = (f, a, up = 4, hold = 6, down = 8) => ramp(f, a, a + up) * (1 - ramp(f, a + up + hold, a + up + hold + down));    // 0 -> 1 -> 0
export const noise = (t, s = 0) => (Math.sin(t * 1.13 + s * 7.1) + Math.sin(t * 2.31 + s * 3.7) * .5 + Math.sin(t * .47 + s * 1.9) * .8) / 2.3;
// blink 0..1; natural irregular rhythm
export const blinkAt = (f, seed = 0) => { let b = 0; for (let i = 0, t = 20 + seed * 13 % 40; t < f + 6; i++) { const d = Math.abs(f - t); if (d < 3) b = Math.max(b, [1, .85, .4][Math.floor(d)]); t += 62 + 48 * Math.abs(Math.sin(i * 2.7 + seed * 5)); } return b; };
// small living motion, merge into any state: set({...idle(f, 1), ...yours})
export const idle = (f, s = 0, a = 1) => ({ t: f, blink: blinkAt(f, s), breath: Math.sin(f * .07 + s) * a, hips: [noise(f * .018, s) * .008 * a, -.004 + Math.sin(f * .07 + s) * .002 * a, 0], bend: [Math.sin(f * .07 + s) * .7 * a, noise(f * .02, s + 2) * 1.6 * a, noise(f * .017, s + 5) * .8 * a], head: [noise(f * .03, s + 1) * 2 * a, noise(f * .024, s + 3) * 3.5 * a, noise(f * .02, s + 4) * 1.6 * a] });
export const mix3 = (a, b) => a.map((v, i) => v + b[i]);
// walk cycle. phase counts full cycles; the body must travel `perCycle` metres each cycle or feet slide. swing: arm swing 0..1
export function walk(phase, { stride = .62, lift = .09, swing = 1, sneak = 0 } = {}) {
  const foot = (o) => { const p = ((phase + o) % 1 + 1) % 1; if (p < .6) { const u = p / .6; return { z: stride * (.5 - u), y: 0, pitch: u < .16 ? -16 * (1 - u / .16) : u > .7 ? 34 * (u - .7) / .3 : 0 }; } const u = (p - .6) / .4, e = u * u * (3 - 2 * u); return { z: stride * (-.5 + e), y: Math.sin(Math.PI * u) * lift, pitch: 34 * (1 - u) ** 2 - 16 * u * u }; };
  const c = Math.cos(phase * 2 * Math.PI), arm = (d) => ({ p: [.17 + sneak * .1, -.93 + .05 * Math.abs(d) + sneak * .2, .05 + d * .3 * swing * (stride / .62)], pole: [.4, 0, -1] });
  return { footL: foot(0), footR: foot(.5), hips: [Math.sin(phase * 2 * Math.PI) * .014, -.026 - sneak * .05 - .014 * Math.cos(phase * 4 * Math.PI + .6), 0], hipRot: [0, -c * 6, 0], bend: [3 + sneak * 8, c * 9, 0], armL: arm(-c), armR: arm(c), perCycle: stride / .6 };
}
// camera from keyframes: [{f, pos, look, fov, roll, ease}] with gentle handheld drift
export function camera(keys, f, { drift = .012, kicks = [] } = {}) {
  let i = 0; while (i < keys.length - 2 && f >= keys[i + 1].f) i++; const a = keys[i], b = keys[i + 1] || a, t = a === b ? 0 : (b.ease || smooth)(clamp((f - a.f) / (b.f - a.f)));
  const o = { pos: lerp(a.pos, b.pos, t), look: lerp(a.look, b.look, t), fov: lerp(a.fov ?? 35, b.fov ?? a.fov ?? 35, t), roll: lerp(a.roll || 0, b.roll || 0, t) }; for (const k of ['blur', 'focus']) if (a[k] !== undefined) o[k] = lerp(a[k], b[k] ?? a[k], t);
  o.pos = o.pos.map((v, j) => v + noise(f * .035, j + 1) * drift); o.look = o.look.map((v, j) => v + noise(f * .03, j + 6) * drift * .6);
  for (const [at, amp] of kicks) { const d = f - at; if (d >= 0 && d < 9) { const k = amp * (1 - d / 9) * (d % 2 ? -1 : 1); o.look[1] += k * .05; o.roll += k * .8; } } return o;
}
// ---- narration timing ----
const V = { a: 'A', e: 'E', i: 'E', o: 'O', u: 'U', y: 'E', m: 'M', b: 'M', p: 'M', f: 'F', v: 'F', w: 'U', l: 'L', d: 'L', t: 'L', n: 'L', s: 'E', r: 'O', h: 'A', k: 'E', g: 'E' };
export function clock(timing) { // timing.json -> lookups by word
  const W = timing.words || [], norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{N}']/gu, '');
  const find = (w, n = 1) => { let c = 0; for (const x of W) if (norm(x.w) === norm(w) && ++c === n) return x; throw Error(`Word "${w}" #${n} is not in the narration`); };
  return { frames: timing.frames, on: (w, n) => find(w, n).from, off: (w, n) => find(w, n).to, // lip shapes when a character speaks the narration
    talk: (f) => { const x = W.find(q => f >= q.from && f < q.to); if (!x) return null; const s = norm(x.w), k = s[Math.min(s.length - 1, Math.floor((f - x.from) / (x.to - x.from) * s.length))]; return { v: V[k] || 'E', amt: .8 }; } };
}
