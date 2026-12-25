// Expressions, eyes, brows and the drawn mouth. Shared by people and animals.
import { THREE, toon, mesh, lin } from './engine.js';
import { clamp } from './sdf.js';
const PI = Math.PI;

// brow: y raise, a angle (+ = angry), c curve. lids: elevation in degrees of the lid edge (up 32 = relaxed, -20 = shut).
// mouth: w width, open 0..1, smile -1..1, round 0..1, teeth 0..1, tongue 0..1, skew -1..1
const E = (by, ba, bc, up, lo, tilt, w, open, smile, o = {}) => ({ by, ba, bc, up, lo, tilt, w, open, smile, round: 0, shut: 0, teeth: 1, tongue: 1, skew: 0, pupil: 1, bskew: 0, ...o });
export const EXPR = {
  neutral: E(0, 0, .5, 34, -42, 0, .75, 0, .18),
  happy: E(.25, -.1, .8, 38, -30, 0, 1, .12, .9),
  grin: E(.2, 0, .8, 36, -26, 0, 1.15, .34, 1, { tongue: 0 }),
  laugh: E(.35, -.15, 1, 24, -20, 0, 1.15, .9, 1, { shut: .6 }),
  sad: E(.25, -.9, .2, 24, -40, -14, .7, 0, -.75),
  cry: E(.3, -1, .2, 24, -30, -14, .85, .5, -.8, { shut: .55 }),
  angry: E(-.65, .9, .2, 24, -30, 16, .8, 0, -.65),
  furious: E(-.8, 1.1, .1, 34, -30, 18, 1.05, .6, -.6, { tongue: 0, pupil: .8 }),
  shocked: E(1, -.2, 1, 66, -62, 0, .55, .85, -.1, { round: .9, teeth: .4, pupil: .62 }),
  scared: E(.8, -.9, .4, 60, -56, -8, .95, .4, -.7, { pupil: .55, tongue: 0 }),
  awe: E(.8, -.15, 1, 56, -50, 0, .6, .4, .25, { round: .6, pupil: 1.2 }),
  smug: E(.15, .1, .6, 12, -26, 0, .8, 0, .75, { skew: .7, bskew: .5 }),
  skeptic: E(-.1, .35, .4, 16, -28, 4, .6, 0, -.25, { skew: -.6, bskew: .9 }),
  confused: E(.3, -.3, .5, 40, -40, 0, .55, .1, -.35, { skew: .6, bskew: .8 }),
  tired: E(-.1, -.55, .3, 4, -30, -8, .65, 0, -.3),
  sleep: E(0, -.3, .5, 24, -30, 0, .7, .1, .05, { round: .4, teeth: 0, shut: 1 }),
  determined: E(-.45, .65, .3, 24, -26, 10, .8, 0, -.12),
  disgust: E(-.35, .5, .3, 14, -14, 6, .8, .16, -.8, { skew: .5 }),
  strain: E(-.6, .75, .2, 24, -20, 10, 1.1, .3, -.3, { tongue: 0, shut: .75 }),
  wired: E(.7, .1, .9, 72, -66, 0, 1.2, .35, .95, { pupil: .42, tongue: 0 }),
};
export const mixExpr = (a, b, t = 0) => { const A = typeof a === 'string' ? EXPR[a] : a, B = typeof b === 'string' ? EXPR[b] : b; if (!A) throw Error('Unknown expression ' + a); const o = {}; for (const k in A) o[k] = B && t ? A[k] + (B[k] - A[k]) * t : A[k]; return natural(o); };
// expressions are authored big, then toned down to believable faces
export const TONE = { amount: .62 };
const natural = (e) => { const k = TONE.amount; return { ...e, by: e.by * k, ba: e.ba * k, bskew: e.bskew * k, up: 21 + (e.up - 34) * k * .62, lo: -20 + (e.lo + 42) * k * .5, tilt: e.tilt * k, w: 1 + (e.w - 1) * k, open: e.open * (k + .1), smile: e.smile * (k + .12), skew: e.skew * k, pupil: 1 + (e.pupil - 1) * k }; };
// mouth shapes for speech
export const VISEMES = { rest: null, M: { open: 0, w: .7, round: 0 }, A: { open: .85, w: .85, round: .1 }, E: { open: .38, w: 1.1, round: 0 }, O: { open: .62, w: .5, round: .95 }, U: { open: .28, w: .36, round: 1 }, F: { open: .14, w: .8, round: 0, tongue: 0 }, L: { open: .4, w: .8, round: .1 } };

const irisTex = new Map();
function eyeTexture(color, slit) {
  const key = color + slit; if (irisTex.has(key)) return irisTex.get(key);
  // equirect map of the eyeball; pole faces +Z so v = angle from the pupil centre
  const make = (pupil) => {
    const c = document.createElement('canvas'); c.width = 256; c.height = 512; const g = c.getContext('2d'), Y = (deg) => deg / 180 * 512;
    g.fillStyle = '#e4dad0'; g.fillRect(0, 0, 256, 512); g.fillStyle = '#2a1a30'; g.fillRect(0, 0, 256, Y(32)); 
    const gr = g.createLinearGradient(0, Y(8), 0, Y(31)); const b = new THREE.Color(color), d = b.clone().multiplyScalar(.45), l = b.clone().lerp(new THREE.Color('#fff'), .3);
    gr.addColorStop(0, '#' + d.getHexString()); gr.addColorStop(.75, color); gr.addColorStop(1, '#' + l.getHexString()); g.fillStyle = gr; g.fillRect(0, 0, 256, Y(31));
    g.fillStyle = '#140a18'; if (slit) for (let x = 0; x < 256; x++) { const a = x / 256 * 2 * PI; g.fillRect(x, 0, 1, Y(17 * pupil * (.3 + .7 * Math.abs(Math.cos(a))))); } else g.fillRect(0, 0, 256, Y(13 * pupil));
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  };
  const o = { small: make(.62), mid: make(1), big: make(1.35) }; irisTex.set(key, o); return o;
}
// one eye: ball + iris, highlight, two lids with a lash line
export function makeEye({ r = .042, iris = '#6b3f22', lid = '#e0a080', lash = '#2a1830', lashes = 0, slit = false, side = 1, stretch = 1.02, skinId }) {
  const g = new THREE.Group(), tex = eyeTexture(iris, slit), ballG = new THREE.SphereGeometry(r, 36, 28); ballG.rotateX(PI / 2);
  const m = toon('#fff', { map: tex.mid, rim: 0 }); m.emissive.set('#fff'); m.emissiveMap = tex.mid; m.emissiveIntensity = .05;
  const inner = new THREE.Group(); g.add(inner); const eyeball = mesh(ballG, m, { parent: inner, cast: false, receive: false });
  const spark = new THREE.MeshBasicMaterial({ color: '#fff' }), hl = new THREE.Group(); g.add(hl);
  for (const [x, y, s] of [[-.2, .2, .11]]) { const k = new THREE.Mesh(new THREE.SphereGeometry(r * s, 12, 10), spark); k.position.set(x * r, y * r, Math.sqrt(1 - x * x - y * y) * r * .97); k.scale.z = .3; k.userData.ghost = true; hl.add(k); }
  const lm = toon(lid, { side: THREE.DoubleSide, rim: .2, sss: .6, skin: true, dabAmt: 0 }), up = new THREE.Group(), lo = new THREE.Group(); g.add(up, lo);
  const shell = (k) => new THREE.SphereGeometry(r * k, 32, 14, 0, 2 * PI, 0, PI / 2), dark = toon(lash, { rim: 0 });
  mesh(shell(1.07), lm, { parent: up, id: skinId, cast: false, receive: false }); mesh(shell(1.025), lm, { parent: lo, id: skinId, cast: false, receive: false });
  const edge = mesh(new THREE.TorusGeometry(r * 1.075, r * .04, 8, 40, PI), dark, { parent: up, ink: false, cast: false }); edge.rotation.x = PI / 2;
  if (lashes) for (let i = 0; i < 3; i++) { const a = (side > 0 ? 1 : -1), t = .5 + i * .24, c = new THREE.ConeGeometry(r * .07, r * .5, 6); c.translate(0, r * .25, 0); const k = mesh(c, dark, { parent: up, ink: false, cast: false }); k.position.set(a * Math.sin(t + .25) * r * 1.07, 0, Math.cos(t + .25) * r * 1.07); k.rotation.set(.95, 0, -a * (.75 + i * .2)); }
  g.scale.set(1, stretch, 1);
  g.set = (e, gx, gy, blink) => { // gaze in degrees
    blink = Math.max(blink, e.shut || 0); const u = e.up + clamp(gy, -20, 20) * .45, L = e.lo + clamp(gy, -20, 20) * .25, mid = -10, a = u + (mid - u) * blink, b = Math.min(L + (mid - L) * blink, a - .5);
    inner.rotation.set(-gy * PI / 180, gx * PI / 180, 0); hl.rotation.set(-gy * PI / 260, gx * PI / 260, 0); hl.visible = a > 15;
    up.rotation.set(-a * PI / 180, 0, side * e.tilt * PI / 180, 'ZXY'); lo.rotation.set((180 - b) * PI / 180, 0, -side * e.tilt * .3 * PI / 180, 'ZXY');
    const t = e.pupil < .8 ? tex.small : e.pupil > 1.15 ? tex.big : tex.mid; if (m.map !== t) { m.map = m.emissiveMap = t; }
  };
  return g;
}
// tapered brow that hugs the head; surf(x,y) returns the head's front z
export function makeBrow({ color, len = .075, thick = .011, side, x = .057, y, surf, lift = .006, hk = 1 }) {
  const N = 9, M = 7, pos = new Float32Array(N * M * 3), idx = []; for (let i = 0; i < N - 1; i++) for (let j = 0; j < M; j++) { const a = i * M + j, b = i * M + (j + 1) % M, c = a + M, d = b + M; side > 0 ? idx.push(a, c, b, b, c, d) : idx.push(a, b, c, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx); const m = mesh(g, toon(color, { side: THREE.DoubleSide }), { cast: false }); m.frustumCulled = false;
  let last = ''; m.set = (e) => {
    const sk = e.bskew * side, by = e.by + sk * .55, key = [by, e.ba, e.bc].map(v => v.toFixed(3)).join(); if (key === last) return; last = key;
    for (let i = 0; i < N; i++) { const t = i / (N - 1), u = t - .5, X = side * (x + u * len), Y = y + hk * (by * .03 + e.ba * u * .055 + e.bc * .011 * (1 - 4 * u * u)), z = surf(X, Y) + lift, th = thick * (.35 + .65 * Math.sin(PI * Math.min(1, .28 + .8 * (1 - t)))) * (t > .97 ? .3 : t < .03 ? .6 : 1);
      for (let j = 0; j < M; j++) { const a = j / M * 2 * PI; pos.set([X, Y + Math.sin(a) * th, z + Math.cos(a) * th * .7], (i * M + j) * 3); } }
    g.attributes.position.needsUpdate = true; g.computeVertexNormals();
  };
  return m;
}
// mouth: a patch moulded to the face with an animated drawing on it
export function makeMouth({ w = .2, h = .15, cy, surf, lip = '#8c3b3f', jawBone, headBone, skeleton, hinge, lift = .0025 }) {
  const nx = 28, ny = 22, P = [], U = [], I = [], SI = [], SW = [], N = [];
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
    const x = (i / nx - .5) * w, y = cy + (.42 - j / ny) * h, z = surf(x, y), e = .004; P.push(x, y, z + lift); U.push(i / nx, 1 - j / ny);
    const n = new THREE.Vector3(-(surf(x + e, y) - surf(x - e, y)) / (2 * e), -(surf(x, y + e) - surf(x, y - e)) / (2 * e), 1).normalize(); N.push(n.x, n.y, n.z);
    const k = clamp((hinge - y) / .05); SI.push(headBone, jawBone, 0, 0); SW.push(1 - k, k, 0, 0); if (i < nx && j < ny) { const a = j * (nx + 1) + i; I.push(a, a + nx + 1, a + 1, a + 1, a + nx + 1, a + nx + 2); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4)); g.setIndex(I);
  const c = document.createElement('canvas'); c.width = 640; c.height = Math.round(640 * h / w); const x = c.getContext('2d'), t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const mat = toon('#fff', { map: t, transparent: true, depthWrite: false, rim: 0 }); mat.polygonOffset = true; mat.polygonOffsetFactor = -4; mat.polygonOffsetUnits = -4;
  const m = mesh(g, mat, { skeleton, cast: false, ghost: true }); m.frustumCulled = false; let last = '';
  m.set = (e) => {
    const key = [e.w, e.open, e.smile, e.round, e.teeth, e.tongue, e.skew].map(v => v.toFixed(2)).join(); if (key === last) return; last = key;
    const S = 640, cx = S / 2, my = c.height * .42, hw = S * .215 * e.w * (1 - .35 * e.round), up = S * (.03 + .05 * e.round) * Math.min(1, e.open * 3), dn = S * .34 * e.open, sm = e.smile * S * .058, sk = e.skew * S * .03;
    x.clearRect(0, 0, S, c.height); x.lineJoin = x.lineCap = 'round';
    const L = [cx - hw, my - sm + sk], R = [cx + hw, my - sm - sk], bow = sm * .9, k = .55 + .35 * e.round;
    if (e.open < .04) {
      const ul = S * .042, ll = S * .056, c1 = hw * .5, my2 = my + bow, seam = () => { x.moveTo(...L); x.bezierCurveTo(cx - c1, my2 + sk * .4, cx + c1, my2 - sk * .4, ...R); };
      x.filter = 'blur(2.5px)'; x.fillStyle = lip; x.globalAlpha = .8; x.beginPath(); seam(); x.bezierCurveTo(cx + c1, my2 - ul * 1.25, cx + hw * .2, my2 - ul * 1.15, cx, my2 - ul * .72); x.bezierCurveTo(cx - hw * .2, my2 - ul * 1.15, cx - c1, my2 - ul * 1.25, ...L); x.fill();
      x.globalAlpha = .55; x.beginPath(); seam(); x.bezierCurveTo(cx + c1 * .95, my2 + ll * 1.35, cx - c1 * .95, my2 + ll * 1.35, ...L); x.fill(); x.globalAlpha = .16; x.fillStyle = '#fff'; x.beginPath(); x.ellipse(cx, my2 + ll * .42, hw * .3, ll * .16, 0, 0, 7); x.fill();
      x.globalAlpha = .13; x.fillStyle = '#3a1822'; x.beginPath(); x.ellipse(cx, my2 + ll * 1.42, hw * .42, ll * .2, 0, 0, 7); x.fill(); x.globalAlpha = .85; x.strokeStyle = '#3b1620'; x.lineWidth = 7; x.beginPath(); seam(); x.stroke(); x.globalAlpha = 1; x.filter = 'none';
    } else {
      const path = () => { x.beginPath(); x.moveTo(...L); x.bezierCurveTo(cx - hw * k, my - up + bow * .7, cx + hw * k, my - up + bow * .7, ...R); x.bezierCurveTo(cx + hw * (k + .25), my + dn * 1.2 + bow * .5, cx - hw * (k + .25), my + dn * 1.2 + bow * .5, ...L); x.closePath(); };
      path(); x.save(); x.filter = 'blur(2px)'; x.strokeStyle = lip; x.lineWidth = 24; x.stroke(); x.filter = 'none'; x.clip(); x.fillStyle = '#2c0d16'; x.fillRect(0, 0, S, c.height);
      if (e.tongue > .05) { x.fillStyle = '#a8505a'; x.beginPath(); x.ellipse(cx, my + dn * 1.02 + bow * .5, hw * .62, dn * .42 * e.tongue, 0, 0, 7); x.fill(); x.strokeStyle = '#7d3540'; x.lineWidth = 5; x.beginPath(); x.moveTo(cx, my + dn * .72 + bow * .5); x.lineTo(cx, my + dn + bow * .5); x.stroke(); }
      if (e.teeth > .05) { const th = Math.min(S * .062, dn * .5 + 8) * e.teeth; x.fillStyle = '#e6dccd'; x.beginPath(); x.moveTo(L[0], L[1] - 60); x.lineTo(...L); x.bezierCurveTo(cx - hw * k, my - up + bow * .7 + th, cx + hw * k, my - up + bow * .7 + th, ...R); x.lineTo(R[0], R[1] - 60); x.fill(); x.strokeStyle = 'rgba(110,80,80,.22)'; x.lineWidth = 2; for (let i = -2; i <= 2; i++) { x.beginPath(); x.moveTo(cx + i * hw * .27, my - up - 40); x.lineTo(cx + i * hw * .27, my - up + bow * .6 + th * .72); x.stroke(); } if (!e.tongue) { x.fillStyle = '#e6dccd'; x.beginPath(); x.ellipse(cx, my + dn * 1.08 + bow * .4, hw * .7, dn * .22, 0, 0, 7); x.fill(); } }
      x.restore(); path(); x.strokeStyle = 'rgba(52,18,26,.7)'; x.lineWidth = 5; x.stroke();
    }
    t.needsUpdate = true;
  };
  return m;
}
