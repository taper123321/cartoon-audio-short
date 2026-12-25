// node tools/render.mjs <outdir> <frames> [--ss 1.5] [--workers 2] [--detail 1]     frames: "0-359", "5,40,90" or "all"
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { serve, launch, open, save } from './browser.mjs';
const A = process.argv.slice(2), opt = (n, d) => { const i = A.indexOf('--' + n); return i < 0 ? d : A.splice(i, 2)[1]; }, ss = opt('ss', '1.5'), detail = opt('detail', '1'), workers = +opt('workers', 2), [out = 'frames', want = 'all'] = A, web = path.join(path.dirname(fileURLToPath(import.meta.url)), '../web'); fs.mkdirSync(out, { recursive: true });
const s = await serve(web), b = await launch(); let bad = null;
try {
  const first = await open(b, `${s.url}?ss=${ss}&detail=${detail}`), total = await first.evaluate('window.frames'), L = want === 'all' ? [...Array(total).keys()] : want.split(',').flatMap(p => { const [a, z] = p.split('-').map(Number); return z === undefined ? [a] : Array.from({ length: z - a + 1 }, (_, i) => a + i); }), file = (f) => path.join(out, `f${String(f).padStart(4, '0')}.jpg`), todo = process.env.RESUME ? L.filter(f => !fs.existsSync(file(f))) : L;
  const n = Math.min(workers, Math.ceil(todo.length / 12) || 1), pages = [first, ...await Promise.all(Array.from({ length: n - 1 }, () => open(b, `${s.url}?ss=${ss}&detail=${detail}`)))]; let i = 0, done = 0; const t = Date.now();
  await Promise.all(pages.map(async (p) => { while (i < todo.length && !bad) { const f = todo[i++]; try { save(file(f), await p.evaluate(x => window.grab(x), f)); } catch (e) { bad = `frame ${f}: ${e.message}`; } if (++done % 60 === 0) console.log(`${done}/${todo.length}  ${((Date.now() - t) / done).toFixed(0)} ms/frame`); } if (p.errs.length) bad ||= p.errs[0].slice(0, 1500); }));
  console.log(bad ? 'FAILED ' + bad : `done: ${done} frames, ${((Date.now() - t) / Math.max(1, done)).toFixed(0)} ms/frame`);
} finally { await b.close(); s.close(); } process.exit(bad ? 1 : 0);
