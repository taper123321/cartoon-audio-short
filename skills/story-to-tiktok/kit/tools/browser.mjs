// Local file server + Chrome (GPU when there is one, software otherwise).
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { execSync } from 'node:child_process';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.wav': 'audio/wav', '.mp3': 'audio/mpeg' };
export function serve(dir) {
  const root = path.resolve(dir);
  return new Promise(ok => { const s = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname)), f = p.endsWith(path.sep) ? p + 'index.html' : p; if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(r); }); s.listen(0, '127.0.0.1', () => ok({ url: `http://127.0.0.1:${s.address().port}/`, close: () => s.close() })); });
}
function playwright() {
  const req = createRequire(import.meta.url); let g = ''; try { g = execSync('npm root -g', { encoding: 'utf8' }).trim(); } catch { }
  for (const n of ['playwright-core', 'playwright', path.join(g, 'playwright-core'), path.join(g, 'playwright')]) try { return req(n); } catch { }
  throw Error('Playwright is missing. Run: npm i -g playwright-core');
}
export async function launch() {
  const { chromium } = playwright(), sw = process.env.SOFTWARE_GL === '1', args = [...(sw ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : process.platform === 'win32' ? ['--use-angle=d3d11'] : []), '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'];
  let err; for (const o of [{ channel: 'chrome' }, { channel: 'msedge' }, {}]) try { return await chromium.launch({ headless: true, args, ...o }); } catch (e) { err = e; } throw err;
}
export async function open(browser, url) {
  const page = await browser.newPage({ viewport: { width: 800, height: 900 } }), errs = []; page.on('console', m => { if (m.type() === 'error' && !/404/.test(m.text())) errs.push(m.text()); }); page.on('pageerror', e => errs.push(String(e)));
  await page.goto(url); await page.waitForFunction('window.ready||window.failed', null, { timeout: 240000 }); const f = await page.evaluate('window.failed'); if (f) throw Error('Page failed:\n' + f); page.errs = errs; return page;
}
export const save = (file, data) => fs.writeFileSync(file, Buffer.from(data.slice(data.indexOf(',') + 1), 'base64'));
