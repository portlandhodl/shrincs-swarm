// Headless MP4 render of the swarm visualizer, using the page's own exporter.
// Usage: node render.mjs [--len 75] [--fps 30] [--size 1920x1080] [--out shrincs-swarm.mp4] [--shot frame.png@0.6]
import { chromium } from 'playwright-core';
import http from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const len = +arg('len', 75), fps = +arg('fps', 30), [w, h] = arg('size', '1920x1080').split('x').map(Number);
const out = path.resolve(arg('out', `shrincs-swarm-${w}x${h}-${len}s.mp4`));
const shot = arg('shot', null), og = arg('og', null), bitrate = +arg('bitrate', 0) || undefined, skipVideo = process.argv.includes('--no-video');

const types = { '.html': 'text/html', '.json': 'application/json', '.js': 'text/javascript' };
const server = http.createServer(async (req, res) => {
  const p = path.join(dir, decodeURIComponent(new URL(req.url, 'http://x').pathname).replace(/^\/$/, '/index.html'));
  if (!p.startsWith(dir)) { res.writeHead(403).end(); return; }
  let body; try { body = await readFile(p); } catch { res.writeHead(404).end(); return; }
  res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }).end(body);
}).listen(0, '127.0.0.1');
await new Promise(r => server.once('listening', r));
const url = `http://127.0.0.1:${server.address().port}/`;

const browser = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  page.on('console', m => m.type() === 'error' && console.error('[page]', m.text()));
  page.on('pageerror', e => console.error('[page error]', e.message));
  await page.goto(url);
  await page.waitForFunction(() => window.__viz && window.__viz.ready(), null, { timeout: 30000 });
  if (shot) {
    const [file, at] = shot.split('@');
    await page.evaluate(u => { const s = document.getElementById('scrub'); s.value = Math.round(u * 1000); s.dispatchEvent(new Event('input')); }, +(at || 0.6));
    await page.locator('#view').screenshot({ path: path.resolve(file) });
    console.log('screenshot', file);
  }
  if (og) {
    const png = await page.evaluate(() => window.__viz.still(1200, 630, 1));
    await writeFile(path.resolve(og), Buffer.from(png.split(',')[1], 'base64'));
    console.log('og image', og);
  }
  if (skipVideo) { await browser.close(); server.close(); process.exit(0); }
  await page.exposeFunction('__progress', u => process.stdout.write(`\rencoding ${Math.round(u * 100)}%`));
  const t0 = Date.now();
  const b64 = await page.evaluate(async o => {
    const bytes = await window.__viz.exportMp4(o, u => window.__progress(u));
    let s = ''; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(s);
  }, { len, fps, w, h, bitrate });
  await writeFile(out, Buffer.from(b64, 'base64'));
  console.log(`\nwrote ${out} in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
} finally { await browser.close(); server.close(); }
