// Render a 3D reconstruction page (src/doc3d) frame by frame to MP4.
// Usage: node src/doc3d/capture3d.cjs <page.html> <out.mp4> [fps=30] [--from s] [--to s] [--still s:out.png ...]
// Serves the repo over a local HTTP server (ES modules cannot load from file://) and drives window.__timelines.
const { chromium } = require('playwright');
const http = require('http'); const fs = require('fs'); const path = require('path'); const { spawn } = require('child_process');
const ROOT = path.resolve(__dirname, '../..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.ttf': 'font/ttf', '.png': 'image/png', '.jpg': 'image/jpeg', '.json': 'application/json' };

function serve() {
  return new Promise(res => {
    const s = http.createServer((q, r) => {
      const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
      if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
    }).listen(0, '127.0.0.1', () => res(s));
  });
}

(async () => {
  const args = process.argv.slice(2);
  const html = args[0], out = args[1], fps = +(args[2] && !args[2].startsWith('--') ? args[2] : 30);
  const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : null; };
  const stills = args.flatMap((a, i) => a === '--still' ? [args[i + 1]] : []);
  const server = await serve();
  const url = `http://127.0.0.1:${server.address().port}/${path.relative(ROOT, path.resolve(html))}`;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('pageerror', e => { console.error('page error:', e.message); process.exit(2); });
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.error('console:', m.text().slice(0, 300)); });
  page.on('requestfailed', r => console.error('failed:', r.url()));
  await page.goto(url);
  await page.waitForFunction(() => window.__timelines, null, { timeout: 300000 });
  await page.evaluate(() => document.fonts.ready);
  const dur = +(await page.evaluate(() => document.body.dataset.duration));
  const seek = (t) => page.evaluate(t => window.__timelines.doc.seek(t), t);
  for (const s of stills) { const [t, f] = s.split(':'); await seek(+t); await page.screenshot({ path: f }); console.log('still', f); }
  if (out && out !== '-') {
    const t0 = +(opt('--from') || 0), t1 = +(opt('--to') || dur), frames = Math.round((t1 - t0) * fps);
    const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const start = Date.now();
    for (let i = 0; i < frames; i++) {
      await seek(t0 + i / fps);
      const buf = await page.screenshot({ type: 'jpeg', quality: 92, timeout: 0 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 60 === 0) console.log(`frame ${i}/${frames}  ${((Date.now() - start) / 1000 / (i + 1)).toFixed(2)} s/frame`);
    }
    ff.stdin.end(); await new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg ' + c))));
    console.log(`${path.basename(out)} ${frames} frames`);
  }
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
