// node render.mjs <folder> <w> <h> <fps> [awal] [akhir] [langkah]  — bisa dilanjutkan: gambar yang sudah ada dilewati.
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright'); import http from 'http'; import fs from 'fs'; import path from 'path';
const [out = 'frames', w = '960', h = '540', fps = '30', a = '0', b = '-1', step = '1'] = process.argv.slice(2);
const root = path.dirname(new URL(import.meta.url).pathname), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); s.end(d); } }); });
await new Promise(r => srv.listen(0, r)); const port = srv.address().port;
const br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await br.newPage({ viewport: { width: +w, height: +h } });
pg.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text().slice(0, 400)); }); pg.on('pageerror', e => console.log('[pageerror]', e.message));
await pg.goto(`http://localhost:${port}/index.html?w=${w}&h=${h}&fps=${fps}`); await pg.waitForFunction('window.READY===true', null, { timeout: 120000 });
const total = await pg.evaluate('window.TOTAL'), end = +b < 0 ? total : Math.min(total, +b); fs.mkdirSync(out, { recursive: true });
const t0 = Date.now(); let n = 0;
for (let f = +a; f < end; f += +step) { const file = path.join(out, `f${String(f).padStart(5, '0')}.png`); if (fs.existsSync(file)) continue;
  await pg.evaluate(f => window.renderFrame(f), f); await pg.screenshot({ path: file + '.tmp', type: 'png' }); fs.renameSync(file + '.tmp', file); n++;
  if (n % 30 === 0) console.log(`frame ${f}/${end}  ${((Date.now() - t0) / n / 1000).toFixed(2)} s/gambar`); }
console.log(`selesai: ${n} gambar baru, ${((Date.now() - t0) / 1000).toFixed(0)} s`); await br.close(); srv.close();
