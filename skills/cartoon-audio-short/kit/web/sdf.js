// Sculpting toolkit: smooth-blended distance shapes -> skinned meshes.
import * as THREE from './vendor/three.module.js';
const { sqrt, max, min, abs, exp, hypot } = Math;
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const bb = (fn, lo, hi) => { fn.lo = lo; fn.hi = hi; return fn; };
const v3 = (r) => (typeof r === 'number' ? [r, r, r] : r);

// ---- shapes (points are [x,y,z]) ----
export const ball = (c, r) => {
  const [cx, cy, cz] = c, [a, b, d] = v3(r), m = min(a, b, d);
  return bb((x, y, z) => {
    x -= cx; y -= cy; z -= cz;
    if (a === b && b === d) return sqrt(x * x + y * y + z * z) - a;
    const k0 = hypot(x / a, y / b, z / d), k1 = hypot(x / (a * a), y / (b * b), z / (d * d));
    return k1 < 1e-6 ? -m : k0 * (k0 - 1) / k1;
  }, [cx - a, cy - b, cz - d], [cx + a, cy + b, cz + d]);
};
export const limb = (a, b, ra, rb = ra) => {
  const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], L = bx * bx + by * by + bz * bz || 1e-9, R = max(ra, rb);
  return bb((x, y, z) => {
    const px = x - a[0], py = y - a[1], pz = z - a[2], h = clamp((px * bx + py * by + pz * bz) / L);
    return sqrt((px - bx * h) ** 2 + (py - by * h) ** 2 + (pz - bz * h) ** 2) - (ra + (rb - ra) * h);
  }, [0, 1, 2].map(i => min(a[i], b[i]) - R), [0, 1, 2].map(i => max(a[i], b[i]) + R));
};
export const tube = (pts, r0, r1 = r0, bulge = 0) => {
  const n = pts.length - 1, R = i => r0 + (r1 - r0) * i / n + bulge * Math.sin(Math.PI * i / n);
  const segs = []; for (let i = 0; i < n; i++) segs.push(limb(pts[i], pts[i + 1], R(i), R(i + 1)));
  return bb((x, y, z) => { let d = 1e9; for (const s of segs) d = min(d, s(x, y, z)); return d; },
    [0, 1, 2].map(i => min(...segs.map(s => s.lo[i]))), [0, 1, 2].map(i => max(...segs.map(s => s.hi[i]))));
};
export const brick = (c, h, r = .01) => bb((x, y, z) => {
  const qx = abs(x - c[0]) - h[0] + r, qy = abs(y - c[1]) - h[1] + r, qz = abs(z - c[2]) - h[2] + r;
  return hypot(max(qx, 0), max(qy, 0), max(qz, 0)) + min(max(qx, qy, qz), 0) - r;
}, c.map((v, i) => v - h[i]), c.map((v, i) => v + h[i]));
// vertical frustum with elliptical section: skirts, robes, hats
export const bell = (c, y0, y1, r0, r1, zs = 1, round = .01) => {
  const R = max(r0, r1), my = (y0 + y1) / 2, hh = abs(y1 - y0) / 2;
  return bb((x, y, z) => {
    const t = clamp((y - y0) / (y1 - y0)), r = r0 + (r1 - r0) * t;
    const q = hypot(x - c[0], (z - c[2]) / zs) - r + round, v = abs(y - my) - hh + round;
    return (hypot(max(q, 0), max(v, 0)) + min(max(q, v), 0) - round) * min(1, zs) * .9;
  }, [c[0] - R, min(y0, y1), c[2] - R * max(1, zs)], [c[0] + R, max(y0, y1), c[2] + R * max(1, zs)]);
};
export const ring = (c, R, r, zs = 1, ys = 1) => bb((x, y, z) => {
  const q = hypot(x - c[0], (z - c[2]) / zs) - R; return (hypot(q, (y - c[1]) / ys) - r) * min(1, zs, ys);
}, [c[0] - R - r, c[1] - r * ys, c[2] - (R + r) * max(1, zs)], [c[0] + R + r, c[1] + r * ys, c[2] + (R + r) * max(1, zs)]);
export const half = (p, n) => { const l = hypot(...n); return (x, y, z) => ((x - p[0]) * n[0] + (y - p[1]) * n[1] + (z - p[2]) * n[2]) / l; }; // inside = opposite the normal
export const turn = (fn, c, e) => {
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...e)), m = new THREE.Matrix4().makeRotationFromQuaternion(q).elements;
  const f = (x, y, z) => { x -= c[0]; y -= c[1]; z -= c[2]; return fn(c[0] + m[0] * x + m[1] * y + m[2] * z, c[1] + m[4] * x + m[5] * y + m[6] * z, c[2] + m[8] * x + m[9] * y + m[10] * z); };
  const r = hypot(...[0, 1, 2].map(i => max(abs(fn.lo[i] - c[i]), abs(fn.hi[i] - c[i]))));
  return bb(f, c.map(v => v - r), c.map(v => v + r));
};
export const grow = (fn, t) => bb((x, y, z) => fn(x, y, z) - t, fn.lo.map(v => v - t), fn.hi.map(v => v + t));

// one continuous form from horizontal slices: rows = [y, half width, front z, back z], top to bottom. pw = squareness
export const form = (rows, pw = 2.2) => {
  const N = 400, n = rows.length, T = []; const cr = (a, b, c, d, t) => b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
  const pts = []; for (let i = 0; i < n - 1; i++) for (let j = 0; j < 40; j++) { const q = [rows[Math.max(0, i - 1)], rows[i], rows[i + 1], rows[Math.min(n - 1, i + 2)]]; pts.push([0, 1, 2, 3].map(k => cr(q[0][k], q[1][k], q[2][k], q[3][k], j / 40))); } pts.push(rows[n - 1]);
  const y1 = rows[0][0], y0 = rows[n - 1][0]; let k = 0; for (let i = 0; i <= N; i++) { const y = y1 + (y0 - y1) * i / N; while (k < pts.length - 2 && pts[k + 1][0] > y) k++; const a = pts[k], b = pts[k + 1], t = clamp((a[0] - y) / (a[0] - b[0] || 1)); T.push([Math.max(1e-4, a[1] + (b[1] - a[1]) * t), a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t]); }
  const mx = Math.max(...rows.map(r => r[1])), at = (y) => { const u = clamp((y1 - y) / (y1 - y0)) * N, i = min(N - 1, u | 0), t = u - i, a = T[i], b = T[i + 1]; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; };
  const f = (x, y, z) => { const [W, F, K] = at(y), c = (F + K) / 2, D = max(1e-4, (F - K) / 2), r = (abs(x / W) ** pw + abs((z - c) / D) ** pw) ** (1 / pw), d = (r - 1) * min(W, D), v = max(y - y1, y0 - y); return v > 0 ? hypot(v, max(0, d)) : max(d, v); };
  return bb(f, [-mx, y0, Math.min(...rows.map(r => r[3]))], [mx, y1, Math.max(...rows.map(r => r[2]))]);
};
const smin = (a, b, k) => { if (k <= 0) return min(a, b); const h = max(k - abs(a - b), 0) / k; return min(a, b) - h * h * k * .25; };

export const DETAIL = { scale: 1 }; // 1 = final quality, 1.5 = quick draft
export class Sculpt {
  constructor() { this.u = []; this.m = []; }
  add(fn, o = {}) { this.u.push({ fn, k: .02, bone: 0, ...o }); return this; }
  both(mk, o = {}) { for (const s of [1, -1]) this.add(mk(s), { ...o, bone: typeof o.bone === 'function' && o.perSide ? o.bone(s) : o.bone }); return this; }
  cut(fn, k = .01) { this.m.push([1, fn, k]); return this; }
  clip(fn, k = .004) { this.m.push([2, fn, k]); return this; }
  dist(x, y, z) {
    let d = 1e9; for (const u of this.act || this.u) d = smin(d, u.fn(x, y, z), u.k);
    for (const [t, fn, k] of this.m) { const e = fn(x, y, z); d = -smin(-d, t === 1 ? e : -e, k); }
    return d;
  }
  get fn() {
    const f = (x, y, z) => this.dist(x, y, z);
    f.lo = [0, 1, 2].map(i => min(...this.u.map(u => u.fn.lo[i]))); f.hi = [0, 1, 2].map(i => max(...this.u.map(u => u.fn.hi[i])));
    return f;
  }
  // step = voxel size in metres; color(x,y,z) -> THREE.Color optional
  geometry(step = .012, color = null) {
    step *= DETAIL.scale;
    const F = (x, y, z) => this.dist(x, y, z), f = this.fn, pad = step * 2.5;
    const lo = f.lo.map(v => v - pad), n = f.hi.map((v, i) => Math.ceil((v + pad - lo[i]) / step) + 1), [nx, ny, nz] = n;
    const g = new Float32Array(nx * ny * nz), B = 6, rad = B * step * .5 * 1.7321 * 1.5;
    // only shapes that can matter near a point are evaluated there
    const near = (x, y, z, m) => { if (this.u.length < 3) return; const ds = this.u.map(u => u.fn(x, y, z)), b = min(...ds); this.act = this.u.filter((u, i) => ds[i] < b + m + u.k * 1.5); };
    for (let k = 0; k < nz; k += B) for (let j = 0; j < ny; j += B) for (let i = 0; i < nx; i += B) {
      this.act = null; const X = lo[0] + (i + B / 2) * step, Y = lo[1] + (j + B / 2) * step, Z = lo[2] + (k + B / 2) * step, c = F(X, Y, Z), skip = abs(c) > rad + step; if (!skip) near(X, Y, Z, 2 * rad);
      for (let c3 = k; c3 < min(k + B, nz); c3++) for (let b = j; b < min(j + B, ny); b++) for (let a = i; a < min(i + B, nx); a++)
        g[a + nx * (b + ny * c3)] = skip ? c : F(lo[0] + a * step, lo[1] + b * step, lo[2] + c3 * step);
    }
    this.act = null; const vid = new Int32Array(nx * ny * nz).fill(-1), P = [], idx = [];
    const at = (i, j, k) => g[i + nx * (j + ny * k)];
    for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      let sx = 0, sy = 0, sz = 0, c = 0;
      const e = (a, b, d, a2, b2, d2) => { const p = at(i + a, j + b, k + d), q = at(i + a2, j + b2, k + d2); if ((p < 0) !== (q < 0)) { const t = p / (p - q); sx += a + (a2 - a) * t; sy += b + (b2 - b) * t; sz += d + (d2 - d) * t; c++; } };
      const s0 = at(i, j, k) < 0;
      if (s0 === at(i + 1, j, k) < 0 && s0 === at(i, j + 1, k) < 0 && s0 === at(i, j, k + 1) < 0 && s0 === at(i + 1, j + 1, k) < 0 && s0 === at(i + 1, j, k + 1) < 0 && s0 === at(i, j + 1, k + 1) < 0 && s0 === at(i + 1, j + 1, k + 1) < 0) continue;
      e(0, 0, 0, 1, 0, 0); e(0, 1, 0, 1, 1, 0); e(0, 0, 1, 1, 0, 1); e(0, 1, 1, 1, 1, 1);
      e(0, 0, 0, 0, 1, 0); e(1, 0, 0, 1, 1, 0); e(0, 0, 1, 0, 1, 1); e(1, 0, 1, 1, 1, 1);
      e(0, 0, 0, 0, 0, 1); e(1, 0, 0, 1, 0, 1); e(0, 1, 0, 0, 1, 1); e(1, 1, 0, 1, 1, 1);
      vid[i + nx * (j + ny * k)] = P.length / 3;
      P.push(lo[0] + (i + sx / c) * step, lo[1] + (j + sy / c) * step, lo[2] + (k + sz / c) * step);
    }
    const V = (i, j, k) => vid[i + nx * (j + ny * k)];
    const quad = (a, b, c, d, flip) => { if (min(a, b, c, d) < 0) return; flip ? idx.push(a, c, b, a, d, c) : idx.push(a, b, c, a, c, d); };
    for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
      const s = at(i, j, k) < 0;
      if (s !== at(i + 1, j, k) < 0) quad(V(i, j - 1, k - 1), V(i, j, k - 1), V(i, j, k), V(i, j - 1, k), !s);
      if (s !== at(i, j + 1, k) < 0) quad(V(i - 1, j, k - 1), V(i - 1, j, k), V(i, j, k), V(i, j, k - 1), !s);
      if (s !== at(i, j, k + 1) < 0) quad(V(i - 1, j - 1, k), V(i, j - 1, k), V(i, j, k), V(i - 1, j, k), !s);
    }
    const N = P.length / 3, nor = new Float32Array(P.length), si = new Uint16Array(N * 4), sw = new Float32Array(N * 4), col = color ? new Float32Array(P.length) : null, h = step * .35;
    for (let v = 0; v < N; v++) {
      let x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], gx, gy, gz; this.act = null; near(x, y, z, .03);
      for (let it = 0; it < 2; it++) {
        gx = F(x + h, y, z) - F(x - h, y, z); gy = F(x, y + h, z) - F(x, y - h, z); gz = F(x, y, z + h) - F(x, y, z - h);
        const l = hypot(gx, gy, gz) || 1; gx /= l; gy /= l; gz /= l;
        if (!it) { const d = clamp(F(x, y, z) * 2 * h / l, -step * .6, step * .6) * .95; x -= gx * d; y -= gy * d; z -= gz * d; }
      }
      P[v * 3] = x; P[v * 3 + 1] = y; P[v * 3 + 2] = z; nor[v * 3] = gx; nor[v * 3 + 1] = gy; nor[v * 3 + 2] = gz;
      const W = new Map(); let best = 1e9; const ds = this.u.map(u => { const d = u.fn(x, y, z); if (d < best) best = d; return d; });
      this.u.forEach((u, i) => { const w = exp(-(ds[i] - best) / .014); if (w < .01) return; const bs = typeof u.bone === 'function' ? u.bone(x, y, z) : [[u.bone, 1]]; for (const [b, bw] of bs) W.set(b, (W.get(b) || 0) + w * bw); });
      const top = [...W].sort((a, b) => b[1] - a[1]).slice(0, 4), sum = top.reduce((a, b) => a + b[1], 0) || 1;
      top.forEach(([b, w], i) => { si[v * 4 + i] = b; sw[v * 4 + i] = w / sum; });
      if (color) { const c = color(x, y, z); col[v * 3] = c.r; col[v * 3 + 1] = c.g; col[v * 3 + 2] = c.b; }
    }
    this.act = null; const G = new THREE.BufferGeometry();
    G.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); G.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    G.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); G.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
    if (color) G.setAttribute('color', new THREE.BufferAttribute(col, 3));
    G.setIndex(idx); return G;
  }
}
