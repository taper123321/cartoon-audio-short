// WORKED EXAMPLE "The 3 A.M. Knock". Copy the structure: plan() -> build() -> frame() -> sounds().
import { THREE, mixLight } from './engine.js';
import { makePerson } from './people.js';
import { CAST } from './cast.js';
import { SETS, room, at, block, panel } from './world.js';
import { clock, camera, ramp, pulse, walk, idle, mix3, smooth, easeOut, back, lerp, clamp, noise } from './motion.js';

// ---- 1. every beat is tied to a spoken word, so a new recording re-times the whole film ----
export function plan(timing) {
  const T = clock(timing), on = (w, n) => T.on(w, n), P = { T, end: timing.frames };
  P.knock1 = on('knocked'); P.hall = on('Nobody') - 3; P.mount = on('So') - 3; P.pov = on('That') - 3; P.opens = on('opened'); P.walk = on('walked') - 6; P.close = on('knocked', 2) - 11; P.knock2 = on('knocked', 2); P.back = on('and') - 3; P.morning = on('bed') - 6;
  P.steps = [0, 1, 2, 3].map(i => P.walk + 5 + i * 13); return P;
}

export async function build(E, timing) {
  const S = { P: plan(timing), sets: {} }, add = (n, ...o) => { const g = new THREE.Group(); o.forEach(x => g.add(x)); E.scene.add(g); S.sets[n] = g; return g; };
  const sleep = { ...CAST.anton, hair: 'messy', top: { type: 'tshirt', color: '#7f8a94' }, bottom: { type: 'pants', color: '#4b4f5c', baggy: .4 }, shoes: { type: 'bare' } };
  S.night = makePerson(sleep); S.day = makePerson(CAST.anton); E.scene.add(S.night.root, S.day.root);
  // bedroom
  S.clock = SETS.clock({ text: '03:00' }); const phone0 = SETS.phone({ glow: '#1a1d26' }); phone0.rotation.x = -Math.PI / 2;
  add('bedroom', room({ w: 3.8, d: 3.8, style: 'wallpaper', wall: '#6f7570', wall2: '#8d8f83' }), at(SETS.bed({ sleeper: true }), -.25, 0, -.8), at(SETS.nightstand(), .62, 0, -1.5), at(S.clock, .6, .5, -1.42, 24), at(SETS.window({ glow: '#2c4675' }), -1.3, .95, -1.86), at(SETS.wardrobe(), 1.45, 0, -1.55), at(SETS.rug(), .9, 0, .3));
  // landing: door 47 in the back wall, a dark hallway behind it
  S.door = SETS.door({ number: '47' }); S.cam = SETS.securityCam(); const inside = room({ w: 1.7, d: 2.4, wall: '#5e5a52', wall2: '#6b665c' }); at(inside, 0, 0, -2.9);
  add('landing', room({ w: 3.3, d: 3.3, h: 2.75, style: 'stairwell', wall: '#4f6b62', wall2: '#a9a698', floor: '#6d6a63', floor2: '#85817a', floorStyle: 'tiles', hole: { side: 'back', x: 0, w: 1.1, h: 2.13 } }), inside, at(S.door, 0, 0, -1.65), at(SETS.mat(), 0, 0, -1.2), at(SETS.elevator(), 1.63, 0, -.45, -90), at(SETS.mailboxes(), -1.6, 0, .15, 90), at(SETS.ceilingLight(), 0, 2.74, -.3));
  at(S.cam, .3, 1.98, 1.12, 180); S.cam.scale.setScalar(1.35); S.sets.landing.add(S.cam);
  // kitchen in the morning
  const cup = SETS.cup(); S.phone = SETS.phone({ draw: (x, w, h) => { x.fillStyle = '#1b2220'; x.fillRect(0, 0, w, h); x.fillStyle = '#5a7468'; x.fillRect(0, h * .22, w, h * .5); x.fillStyle = '#2e2420'; x.fillRect(w * .36, h * .3, w * .28, h * .42); x.fillStyle = '#d33'; x.beginPath(); x.arc(w * .13, h * .28, 9, 0, 7); x.fill(); } });
  add('kitchen', room({ w: 3.6, d: 3.4, wall: '#7f8a80', wall2: '#a7a592', floorStyle: 'tiles', floor: '#6b625a', floor2: '#8a8074' }), at(SETS.counter({ w: 1.8 }), -.75, 0, -1.4), at(SETS.stove(), .47, 0, -1.4), at(SETS.fridge(), 1.2, 0, -1.38), at(SETS.window({ glow: '#a3b4c0', power: .8, curtain: '#a89878', day: true }), -.65, 1.12, -1.66), at(SETS.table({ w: 1.15 }), 0, 0, .52), at(SETS.chair(), 0, 0, -.12), at(cup, .3, .74, .42), at(SETS.plant(), -1.2, .9, -1.4));
  S.day.hold(S.phone, 'R'); S.phone.position.set(0, -.02, .035); S.phone.rotation.set(0, 0, 0);
  S.lights = { bulb: E.lamp({ pos: [0, 2.45, -.3], color: '#ffd9a0', power: 5, reach: 6 }), clock: E.lamp({ pos: [.62, .62, -1.15], color: '#ff4a30', power: .16, reach: 2 }), hall: E.lamp({ pos: [0, 1.9, -2.7], color: '#ffb870', power: 0, reach: 4 }), phone: E.lamp({ pos: [0, 1.2, .3], color: '#a9c8f0', power: 0, reach: 1.4 }) };
  return S;
}

// ---- 2. one frame ----
const show = (S, n) => { for (const k in S.sets) S.sets[k].visible = k === n; };
export function frame(S, f) {
  const { P, lights: L } = S, N = S.night, D = S.day; N.set({ visible: false }); D.set({ visible: false }); L.bulb.intensity = L.clock.intensity = L.hall.intensity = L.phone.intensity = 0; S.phone.visible = false;

  if (f < P.hall) { // in bed, wide awake at the knock
    show(S, 'bedroom'); L.clock.intensity = .55; const up = ramp(f, P.knock1 + 3, P.knock1 + 15, back), wake = ramp(f, 14, 24); const i = idle(f, 1);
    N.set({ ...i, pos: [-.25, .6, .06], tilt: [-90, 0, 0], bend: [2 + up * 40, 0, 0], head: [10 + 6 * up, -8 + 34 * wake - 12 * up, 0], expr: ['tired', up > .1 ? 'shocked' : 'scared', Math.max(wake * .75, up)], gaze: [14 * wake, 2], blink: f < 12 ? 0 : i.blink * (1 - up), armL: 'belly', armR: 'chest' });
    return { ...camera([{ f: 0, pos: [1.2, 1.3, .42], look: [.26, .66, -1.45], fov: 40 }, { f: P.knock1 - 8, pos: [.98, 1.22, .16], look: [.0, .72, -1.42], fov: 38 }, { f: P.knock1 + 10, pos: [.95, 1.22, .16], look: [-.24, .88, -1.3], fov: 41 }, { f: P.hall, pos: [.86, 1.2, .08], look: [-.24, .9, -1.28], fov: 39 }], f, { kicks: [[P.knock1, .5], [P.knock1 + 6, .4], [P.knock1 + 12, .4]] }), light: { ...mixLight('night', 'night', 0), az: -30, el: 38, sunI: 1.25 }, center: [0, .5, -.8], span: 3, blur: 7 };
  }
  if (f < P.mount) { // he looks out: nobody
    show(S, 'landing'); S.cam.visible = false; const t = f - P.hall, o = ramp(f, P.hall + 1, P.hall + 13, easeOut), look = lerp(0, -52, ramp(f, P.hall + 12, P.hall + 20)) + lerp(0, 104, ramp(f, P.hall + 24, P.hall + 35)); S.door.open(o * .8); L.bulb.intensity = 5 + noise(f * .9) * .25; L.hall.intensity = 1.2 * o;
    const go = ramp(f, P.hall + 5, P.hall + 21), w = walk(go * .89, { stride: .62 }), reach = ramp(f, P.hall + 14, P.hall + 24);
    N.set({ ...idle(f, 2), ...(go < 1 ? { footL: w.footL, footR: w.footR, hips: w.hips } : {}), pos: [.06, 0, -2.6 + .92 * go], bend: [12 * go, look * .22, 0], head: [2, look * .78, 0], gaze: [look * .3, 0], expr: ['scared', 'confused', ramp(f, P.hall + 24, P.hall + 36)], armL: 'relaxed', armR: ['rest', { p: [.42, -.18, .55], pole: [.8, -.9, -.2], f: [0, .8, .5], m: [-.3, -.4, .9], g: 'relaxed' }, reach] });
    return { ...camera([{ f: P.hall, pos: [.62, 1.5, 1.3], look: [.02, 1.22, -1.7], fov: 44 }, { f: P.mount, pos: [.4, 1.5, .75], look: [.02, 1.32, -1.7], fov: 42 }], f), light: { ...mixLight('indoor', 'night', .35), sunI: .5 }, center: [0, 1, -1], span: 3.5, blur: 4 };
  }
  if (f < P.pov) { // he fits a camera
    show(S, 'landing'); S.cam.visible = true; S.door.open(0); L.bulb.intensity = 6.5; const t = f - P.mount, done = ramp(f, P.pov - 26, P.pov - 14, back), tw = Math.sin(t * .75) * (1 - done); S.cam.head.rotation.set(.32, (1 - done) * .25 * Math.sin(t * .3), 0); S.cam.led.visible = done > .5;
    D.set({ ...idle(f, 3), pos: [.08, 0, .86], yaw: 6, head: [-17 + 8 * done, 6, 3], gaze: [6, 12], expr: ['determined', 'smug', done], armL: [{ world: [.31, 1.86 + tw * .006, 1.05], pole: [1, -.4, .1], f: [-.05 + tw * .15, 1, .3], m: [-.4 + tw * .3, 0, .9], g: 'pinch' }, 'hip', done], armR: 'relaxed', bend: [-4, 0, 2 * tw], blink: 0 });
    return { ...camera([{ f: P.mount, pos: [-.78, 2.3, 2.0], look: [.17, 1.86, .85], fov: 50 }, { f: P.pov, pos: [-.55, 2.12, 2.02], look: [.17, 1.82, .85], fov: 46 }], f), light: { ...mixLight('indoor', 'day', .25), az: -28, el: 48, sunI: 1.25 }, center: [0, 1.2, .4], span: 3, blur: 6 };
  }
  if (f >= P.close && f < P.back) { // face to face with a sleeping man, knocking
    show(S, 'landing'); S.cam.visible = false; S.door.open(0); L.bulb.intensity = 4.5; const k = [0, 6, 12].reduce((m, d) => Math.max(m, pulse(f, P.knock2 + d - 3, 3, 0, 3)), 0), A = (z) => ({ world: [.0, 1.36, z], pole: [.9, -1, 0], f: [-.1, .25, 1], m: [-.2, -1, .1], g: 'fist' });
    N.set({ ...idle(f, 4), blink: 1, pos: [.14, 0, -1.15], yaw: 180, bend: [6, 0, 3], head: [13, 5, 9], expr: 'sleep', armR: [A(-1.33), A(-1.462), k], armL: 'rest' });
    return { ...camera([{ f: P.close, pos: [-1.32, 1.56, -.8], look: [.08, 1.4, -1.24], fov: 43 }, { f: P.back, pos: [-1.16, 1.54, -.84], look: [.08, 1.42, -1.24], fov: 41 }], f, { kicks: [[P.knock2, .25], [P.knock2 + 6, .25], [P.knock2 + 12, .25]] }), light: { ...mixLight('indoor', 'night', .5), az: -118, el: 30, sunI: 1.3 }, center: [0, 1, -1], span: 3, blur: 7 };
  }
  if (f < P.morning) { // what the camera saw
    show(S, 'landing'); S.cam.visible = false; L.bulb.intensity = 2.6 * (1 - .75 * Math.max(pulse(f, P.pov + 38, 1, 1, 2), pulse(f, P.pov + 45, 1, 3, 2), pulse(f, P.opens - 22, 1, 1, 3))); const o = ramp(f, P.opens - 2, P.opens + 16, smooth), again = f >= P.back, t = f - P.walk, ph = Math.max(0, t) / 26; L.hall.intensity = 0;
    if (!again) { const w = walk(ph, { stride: .46, lift: .05, swing: .25 }), z = Math.min(ph * w.perCycle, 1.75), stop = ramp(z, 1.55, 1.75, (x) => clamp(x)); S.door.open(o); if (f > P.opens) N.set({ ...idle(f, 4), ...(t > 0 && stop < 1 ? w : {}), blink: 1, expr: 'sleep', pos: [0, 0, -2.55 + z], head: [16, 0, 9], armL: 'rest', armR: 'rest' }); }
    else { const u = f - P.back, w = walk(u / 26, { stride: .46, lift: .05, swing: .25 }); S.door.open(1 - ramp(f, P.back + 24, P.back + 36)); N.set({ ...idle(f, 4), ...w, blink: 1, expr: 'sleep', yaw: 180, pos: [0, 0, -1.25 - u / 26 * w.perCycle], head: [16, 0, 9], armL: 'rest', armR: 'rest', visible: u < 34 }); }
    const sec = again ? 21 + (f - P.back) / 30 : 58 + (f - P.opens + 40) / 30, ts = again ? `03:00:${String(Math.floor(sec)).padStart(2, '0')}` : sec < 60 ? `02:59:${String(Math.max(0, Math.floor(sec))).padStart(2, '0')}` : `03:00:${String(Math.floor(sec - 60)).padStart(2, '0')}`;
    return { pos: [.3 + noise(f * .2, 1) * .0015, 2.24, 1.5], look: [-.02 + noise(f * .2, 2) * .0015, .86, -1.7], fov: again ? 60 : 60 - 9 * ramp(f, P.pov, P.opens + 4) + 9 * ramp(f, P.opens + 4, P.opens + 9, easeOut), light: { ...mixLight('night', 'indoor', .25), sky: '#5f8a7c', sun: '#a8d8c4', sunI: .9, az: 12, el: 50, hemi: .9 }, center: [0, 1, -1], span: 3.5, paint: 2.2, bloom: .7,
      overlay: (x, W, H) => { x.fillStyle = 'rgba(10,40,30,.16)'; x.fillRect(0, 0, W, H); x.fillStyle = 'rgba(0,0,0,.11)'; for (let y = f % 6; y < H; y += 6) x.fillRect(0, y, W, 2); const g = ((f * 97) % 211) / 211 * H; x.fillStyle = 'rgba(200,255,230,.045)'; x.fillRect(0, g, W, 70); x.font = '600 44px Consolas,monospace'; x.shadowColor = '#000'; x.shadowBlur = 8; x.fillStyle = '#dfeee6'; x.fillText(ts, W - 290, 150); x.fillText('CAM 1', 70, H - 190); if (f % 30 < 18) { x.fillStyle = '#e03a2c'; x.beginPath(); x.arc(88, 135, 15, 0, 7); x.fill(); } x.fillStyle = '#dfeee6'; x.fillText('REC', 118, 150); } };
  }
  // morning: he watches it back
  show(S, 'kitchen'); S.phone.visible = true; L.phone.intensity = .035; const r = ramp(f, P.morning + 5, P.morning + 13, back), g = ramp(f, P.morning + 24, P.morning + 32);
  D.set({ ...idle(f, 5, 1.4), pos: [0, 0, -.12], hips: [0, -.42, 0], footL: { z: .42, y: 0 }, footR: { z: .42, y: 0 }, bend: [15 - 6 * r, 0, 0], head: [15 - 17 * g, -9 + 9 * g, 0], gaze: [-12 * (1 - g), -14 * (1 - g)], blink: 0, expr: ['tired', 'shocked', r], armR: { p: [-.1, -.16, .66], pole: [.7, -1, 0], f: [-.45, .55, .55], m: [-.85, .1, -.5], g: 'grip' }, armL: ['carry', 'mouth', ramp(f, P.morning + 12, P.morning + 24)] });
  return { ...camera([{ f: P.morning, pos: [.42, 1.36, 1.75], look: [0, 1.1, 0], fov: 34 }, { f: P.end, pos: [.2, 1.32, 1.3], look: [0, 1.15, 0], fov: 33, ease: easeOut }], f), light: { ...mixLight('day', 'dawn', .35), az: -42, el: 36, sunI: 1.55, hemi: .8 }, center: [0, 1, 0], span: 3, blur: 8 };
}

// ---- 3. sound list: same numbers as the picture ----
export function sounds(timing) {
  const P = plan(timing), k = (at, o) => ({ name: 'knock', at, args: { n: 3, gap: .2 }, ...o });
  return {
    ambience: [{ name: 'room_night', from: 0, to: P.hall, gain: 1 }, { name: 'stairwell', from: P.hall, to: P.mount, gain: 3 }, { name: 'stairwell', from: P.mount, to: P.pov, gain: 1 }, { name: 'stairwell', from: P.pov, to: P.morning, gain: 4 }, { name: 'kitchen', from: P.morning, gain: 4 }],
    sfx: [...Array.from({ length: Math.floor(P.hall / 30) }, (_, i) => ({ name: 'clock_tick', at: 6 + i * 30, gain: -13, space: 'room', dist: 1.2, pan: .5 })), k(P.knock1, { gain: 1, space: 'corridor', dist: 4, pan: -.3 }), { name: 'bed_creak', at: P.knock1 + 4, gain: -8, space: 'room' }, { name: 'breath', at: P.knock1 + 9, args: { L: .5 }, gain: -8, space: 'room', dist: 1 },
      { name: 'lock', at: P.hall - 4, gain: -6, space: 'stairwell', dist: 1.5 }, { name: 'door_open', at: P.hall + 1, gain: -4, space: 'stairwell', dist: 1.8 },
      { name: 'drill', at: P.mount + 2, gain: -10, args: { L: .6 }, space: 'stairwell', dist: 1.2 }, { name: 'screw', at: P.mount + 24, args: { n: 3 }, gain: -12, space: 'stairwell', dist: 1 }, { name: 'beep', at: P.pov - 16, gain: -11, args: { f: 2100, L: .08 }, space: 'stairwell', dist: 1 },
      { name: 'tv_static', at: P.pov + 38, gain: -20, args: { L: .25 }, space: 'stairwell', dist: 3 }, { name: 'glitch', at: P.pov, gain: -10, space: 'dry' }, { name: 'door_open', at: P.opens - 2, gain: -1, space: 'stairwell', dist: 3 }, ...P.steps.map((at, i) => ({ name: 'step_carpet', at, gain: -4, space: 'stairwell', dist: 2.5, pan: i % 2 ? .08 : -.08 })),
      k(P.knock2, { gain: 3, space: 'stairwell', dist: 1, pan: .2 }), ...[4, 17, 30].filter(d => P.back + d < P.morning).map(d => ({ name: 'step_carpet', at: P.back + d, gain: -5, space: 'stairwell', dist: 3 })), ...[12, 20].filter(d => P.hall + d < P.mount).map((d, i) => ({ name: 'step_carpet', at: P.hall + d, gain: -8, space: 'stairwell', dist: 2, pan: i ? .1 : -.1 })), ...(P.back + 26 < P.morning ? [{ name: 'door_close', at: P.back + 26, gain: -2, space: 'stairwell', dist: 3 }] : []), { name: 'cup_down', at: P.morning + 3, gain: -7, space: 'kitchen', dist: 1.2 }, { name: 'breath', at: P.morning + 8, gain: -9, args: { L: .6 }, space: 'kitchen', dist: 1 }],
  };
}
