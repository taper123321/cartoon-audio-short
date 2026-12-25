// Character test sheets: every cell is one character/pose/camera.
import { THREE, createEngine, mesh, toon } from './engine.js';
import { DETAIL } from './sdf.js';
import * as people from './people.js';
import * as animals from './animals.js';
const VIEWS = { full: { d: 5.4, y: .9, fov: 27 }, head: { d: 1.5, fov: 19 }, bust: { d: 2.3, drop: .22, fov: 24 }, hand: { d: 1.2, y: .8, fov: 22 } };
export function castSheet(cells, { cols = 4, W = 420, H = 700, light = 'day', ss = 1.5, detail = 1 } = {}) {
  DETAIL.scale = detail;
  const E = createEngine({ W, H, ss }), rows = Math.ceil(cells.length / cols), out = document.createElement('canvas'); out.width = W * cols; out.height = H * rows; const g = out.getContext('2d'), cache = new Map();
  mesh(new THREE.CircleGeometry(30, 48).rotateX(-Math.PI / 2), toon('#6f7560', { dab: 2 }), { parent: E.scene, ink: false, cast: false });
  cells.forEach((c, i) => {
    const key = JSON.stringify(c.who); if (!cache.has(key)) { const p = c.who.species ? animals.makeAnimal(c.who) : people.makePerson(c.who); E.scene.add(p.root); cache.set(key, p); }
    for (const p of cache.values()) p.root.visible = false; const p = cache.get(key); p.set({ yaw: 0, ...(c.state || {}), visible: true });
    const v = { ...VIEWS[c.view || 'full'], ...(c.cam || {}) }, a = (c.turn || 0) * Math.PI / 180, h = c.who.height || 1; if (v.y === undefined) { v.y = (p.headAt()[1] - (v.drop || 0)) / h; }
    E.render({ pos: [Math.sin(a) * v.d, v.y * h + (v.up || .04), Math.cos(a) * v.d], look: v.look || [0, v.y * h, 0], fov: v.fov, light: c.light || light, center: [0, .8, 0], span: 2.4 });
    g.drawImage(E.renderer.domElement, (i % cols) * W, Math.floor(i / cols) * H); if (c.label) { g.fillStyle = '#fffc'; g.fillRect((i % cols) * W, Math.floor(i / cols) * H, W, 30); g.fillStyle = '#222'; g.font = '20px system-ui'; g.fillText(c.label, (i % cols) * W + 8, Math.floor(i / cols) * H + 22); }
  });
  return out.toDataURL('image/jpeg', .9);
}
