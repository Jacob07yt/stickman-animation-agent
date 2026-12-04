// Automatic layout check for sketch-kit scenes: plays every composition and looks for the problems a human
// checker keeps finding by eye. Seeks each scene's timeline every STEP seconds and measures what is on screen.
//   overlap  - two visible text items overlapping (labels on labels, captions on map names)
//   covers   - visible text sitting on a person or ship it does not belong to
//   cutoff   - a visible object partly outside the frame (a horse cut off at the edge); skipped while zoomed in
//   hidden   - text partly covered by an opaque card or box drawn on top of it (a label peeking out under a card)
//   overflow - text running past the edge of its own card, paper or box (a headline wider than the newspaper)
// Text completely covered by an opaque box drawn later (e.g. a full-screen overlay) counts as not visible.
// A problem must last at least MIN_S seconds (so things passing each other in motion are ignored).
// Usage: node src/render/layout_check.cjs projects/<slug> [step=0.2]
// Writes projects/<slug>/gate/layout.json and prints one line per problem. Exit code 1 if any problem.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const MIN_S = { overlap: 0.4, covers: 0.8, cutoff: 0.4, hidden: 0.4, overflow: 0.3 };

function collect() {
  const W = +document.body.dataset.width || 1920, H = +document.body.dataset.height || 1080;
  const opac = el => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentNode) { const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= parseFloat(cs.opacity); } return o; };
  const owner = el => { for (let e = el; e && e.nodeType === 1; e = e.parentNode) if (e.id) return e.id; return '?'; };
  const box = el => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
  const inter = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
  const fillOf = el => { const f = getComputedStyle(el).fill; return f && f !== 'none' && !f.startsWith('url') && !/rgba\(.*,\s*0\)$/.test(f); };
  const later = (a, b) => !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) && !b.contains(a);
  const opaque = [...document.querySelectorAll('svg rect')].filter(r => fillOf(r) && opac(r) > 0.8).map(r => ({ el: r, id: owner(r), b: box(r) }));
  const texts = [...document.querySelectorAll('svg text')].filter(t => t.textContent.trim() && opac(t) > 0.35)
    .map(t => ({ id: owner(t), s: t.textContent.trim().slice(0, 40), b: box(t), el: t }))
    .filter(t => !opaque.some(r => later(t.el, r.el) && !r.el.parentNode.contains(t.el) && inter(t.b, r.b) >= 0.92 * t.b.w * t.b.h));
  const figs = [...document.querySelectorAll('svg g.body, svg g.ship')].filter(f => opac(f) > 0.35)
    .map(f => ({ id: owner(f.parentNode === f.ownerSVGElement ? f : f.parentNode), b: box(f), el: f }));
  const cam = document.getElementById('cam');
  const zoom = cam && cam.getCTM ? Math.hypot(cam.getCTM().a, cam.getCTM().b) : 1;
  const isTop = e => { const p = e.parentNode && e.parentNode.closest ? e.parentNode.closest('[id]') : null;
    return !p || p.tagName === 'svg' || p.id === 'cam'; };
  const tops = [...document.querySelectorAll('svg [id]')].filter(e => e.tagName !== 'svg' && e.id !== 'cam' && isTop(e)
    && !e.querySelector('[id]') && opac(e) > 0.35).map(e => ({ id: e.id, b: box(e) }));
  const boxes = opaque.filter(r => r.b.w * r.b.h > 15000 && r.b.w * r.b.h < 0.6 * W * H);
  // same parent = same rotation/scale: compare in local coordinates so rotated papers do not inflate the boxes
  const local = el => { // bbox in the parent's coordinates (applies the element's own transform, e.g. rotated text)
    const b = el.getBBox(), m = el.transform && el.transform.baseVal.consolidate();
    if (!m) return { x: b.x, y: b.y, w: b.width, h: b.height };
    const M = m.matrix, pts = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
      .map(([x, y]) => [M.a * x + M.c * y + M.e, M.b * x + M.d * y + M.f]);
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    return { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
  };
  const out = [];
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const a = texts[i], b = texts[j]; if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
    const same = a.el.parentNode === b.el.parentNode;
    const A = same ? local(a.el) : a.b, B = same ? local(b.el) : b.b;
    const ov = inter(A, B) / Math.max(1, Math.min(A.w * A.h, B.w * B.h));
    const pad = r => ({ x: r.x - 6, y: r.y, w: r.w + 12, h: r.h }); // words need a visible gap on the same line
    const touch = !same && inter(pad(A), pad(B)) > 0 && Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y) > 0.5 * Math.min(A.h, B.h);
    if (ov > 0.12 || touch) out.push({ type: 'overlap', key: `"${a.s}" (${a.id}) x "${b.s}" (${b.id})` });
  }
  for (const t of texts) for (const f of figs) {
    if (f.el.parentNode.contains(t.el)) continue; // a person's own name label
    const ov = inter(t.b, f.b) / Math.max(1, t.b.w * t.b.h);
    if (ov > 0.25) out.push({ type: 'covers', key: `"${t.s}" (${t.id}) on ${f.id}` });
  }
  // text on a drawn prop (table, podium, radio, stamp...): sample points inside the text and ask the browser
  // which shapes are really painted there. A hit on another object's shape (not its own group, not the map,
  // the sea or a full-screen backdrop) at 3+ of 15 points means the label sits on a drawing.
  const ownerEl = el => { for (let e = el; e && e.nodeType === 1; e = e.parentNode) if (e.id) return e; return null; };
  for (const t of texts) {
    const hits = new Map(); const { x, y, w, h } = t.b;
    for (let i = 1; i <= 5; i++) for (let j = 1; j <= 3; j++) {
      const px = x + w * i / 6, py = y + h * j / 4; if (px < 0 || py < 0 || px > W || py > H) continue;
      for (const el of document.elementsFromPoint(px, py)) {
        if (el.tagName === 'text' || el.tagName === 'tspan' || el.tagName === 'svg' || el.closest('text')) continue;
        if (opac(el) < 0.35) continue;
        const o = ownerEl(el); // only the topmost visible shape counts: a label on its own paper hides what is beneath
        if (!o || o.contains(t.el) || t.el.contains(o) || o.id === 'cam' || o.closest('#map')) break;
        const ob = box(o); if (ob.w * ob.h > 0.15 * W * H) continue; // maps, sea, backdrops
        if (['path', 'line', 'polyline'].includes(el.tagName) && getComputedStyle(el).fill === 'none' && el.getAttribute('stroke-dasharray')) continue; // dashed routes/arrows
        hits.set(o.id, (hits.get(o.id) || 0) + 1); break;
      }
    }
    for (const [id, n] of hits) if (n >= 3) out.push({ type: 'covers', key: `"${t.s}" (${t.id}) on ${id}` });
  }
  for (const t of texts) for (const r of boxes) {
    if (r.el.parentNode.contains(t.el)) continue;
    if (!(t.el.compareDocumentPosition(r.el) & Node.DOCUMENT_POSITION_FOLLOWING)) continue; // box is drawn under the text
    const c = inter(t.b, r.b) / Math.max(1, t.b.w * t.b.h);
    if (c > 0.08 && c < 0.92) out.push({ type: 'hidden', key: `"${t.s}" (${t.id}) half under ${r.id}` });
  }
  for (const t of texts) { // text spilling out of the card/paper it sits on (a rect drawn just before it in the same group)
    const r = [...t.el.parentNode.children].filter(c => c.tagName === 'rect' && later(c, t.el) && fillOf(c)).pop();
    if (!r) continue;
    const T = local(t.el), R = local(r), inside = inter(T, R) / Math.max(1, T.w * T.h);
    const over = Math.max(R.x - T.x, T.x + T.w - (R.x + R.w), R.y - T.y, T.y + T.h - (R.y + R.h));
    if (inside > 0.5 && over > 4) out.push({ type: 'overflow', key: `"${t.s}" (${t.id}) ${Math.round(over)} px past its box` });
  }
  if (zoom < 1.05) for (const e of tops) {
    const { x, y, w, h } = e.b; if (w * h > 0.15 * W * H || w * h < 400) continue; // big shapes (sea, range rings) may bleed off on purpose
    const inside = inter(e.b, { x: 0, y: 0, w: W, h: H }) / (w * h);
    const over = Math.max(-x, -y, x + w - W, y + h - H);
    if (over > 12 && inside > 0.3) out.push({ type: 'cutoff', key: `${e.id} (${Math.round(over)} px outside)` });
  }
  return out;
}

(async () => {
  const proj = path.resolve(process.argv[2]); const step = +(process.argv[3] || 0.2);
  const files = fs.readdirSync(path.join(proj, 'compositions')).filter(f => /^scene-\d+\.html$/.test(f)).sort();
  const browser = await chromium.launch();
  const problems = [];
  for (const f of files) {
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
    await page.goto('file://' + path.join(proj, 'compositions', f));
    const size = await page.evaluate(() => ({ w: +document.body.dataset.width || 1920, h: +document.body.dataset.height || 1080 }));
    if (size.w !== 1920 || size.h !== 1080) { await page.setViewportSize({ width: size.w, height: size.h }); await page.reload(); }
    await page.evaluate(() => document.fonts.ready);
    const dur = +(await page.evaluate(() => document.body.dataset.duration));
    const open = new Map();
    const close = (k, t) => { const o = open.get(k); open.delete(k);
      if (t - o.t0 >= MIN_S[o.type]) problems.push({ scene: f.replace('.html', ''), type: o.type, what: o.key, from: +o.t0.toFixed(1), to: +t.toFixed(1) }); };
    for (let t = 0; t <= dur + 1e-6; t += step) {
      await page.evaluate(t => { Object.values(window.__timelines)[0].seek(t, false); }, t);
      const now = new Map((await page.evaluate(collect)).map(p => [p.type + '|' + p.key, p]));
      for (const k of [...open.keys()]) if (!now.has(k)) close(k, t);
      for (const [k, p] of now) if (!open.has(k)) open.set(k, { ...p, t0: t });
    }
    for (const k of [...open.keys()]) close(k, dur);
    await page.close();
  }
  await browser.close();
  fs.mkdirSync(path.join(proj, 'gate'), { recursive: true });
  fs.writeFileSync(path.join(proj, 'gate', 'layout.json'), JSON.stringify(problems, null, 1));
  for (const p of problems) console.log(`${p.scene} ${p.from}-${p.to}s ${p.type}: ${p.what}`);
  console.log(`layout: ${problems.length} problem(s) in ${files.length} scene(s)`);
  process.exit(problems.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(3); });
