import { THREE } from './engine.js';
import { clamp } from './sdf.js';
export const D2R = Math.PI / 180, V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
export const quat = (a) => new THREE.Quaternion().setFromEuler(new THREE.Euler(a[0] * D2R, a[1] * D2R, a[2] * D2R, 'YXZ'));
export const basis = (d, n) => { const z = n.clone().addScaledVector(d, -n.dot(d)).normalize(), y = z.clone().cross(d); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(d, y, z)); };
// two-bone IK. S0 root, T target, pole = where the joint points; returns rotations from the rest pose
export function limbSolve(S0, T, L1, L2, pole, d0, n0) {
  const v = T.clone().sub(S0), D = clamp(v.length(), Math.abs(L1 - L2) + .02, (L1 + L2) * .999); v.normalize(); const p = pole.clone().addScaledVector(v, -pole.dot(v)).normalize();
  const a = (L1 * L1 - L2 * L2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, L1 * L1 - a * a)), E = S0.clone().addScaledVector(v, a).addScaledVector(p, h), W = S0.clone().addScaledVector(v, D), n = v.clone().cross(p).negate(), i = basis(d0, n0).invert();
  return { u: basis(E.clone().sub(S0).normalize(), n).multiply(i), f: basis(W.clone().sub(E).normalize(), n).multiply(i), W };
}
