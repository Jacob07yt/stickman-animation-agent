// Quiklee 3D reconstruction engine (three.js): clay-model documentary look, rendered frame by frame.
//
// A scene page imports this module, builds its set, and declares shots:
//   const D = createDoc({ duration: 24 });
//   D.shot(0, 4, { setup() {...}, update(lt, t) {...} });   // lt = seconds into the shot
//   D.done();                                                // exposes window.__timelines for the renderer
// Render a page with: node src/doc3d/capture3d.cjs <page.html> <out.mp4>
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export { THREE };
export const W = 1920, H = 1080;

// ---------------------------------------------------------------- palette (muted clay with evidence accents)
export const C = {
  clay: 0xe8e4dc, clay2: 0xd9d4ca, roof: 0x9aa3ab, road: 0xc9c5bc, pave: 0xdedad2, grass: 0xb4bd9f, tree: 0x9aa886,
  water: 0x9db2bb, glass: 0xbfd6df, dark: 0x3a3f47, hivis: 0xf2c230, skin: 0xd9b89c, red: 0xd23b2c, white: 0xffffff,
  blueprint: 0x2f6fb0, paper: 0xf4f1ea,
};
const MATS = {};
export function mat(color, o = {}) {
  const k = color + JSON.stringify(o);
  if (!MATS[k]) MATS[k] = new THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.92, metalness: 0 }, o));
  return MATS[k];
}

// ---------------------------------------------------------------- deterministic random
export function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

// ---------------------------------------------------------------- geometry helpers
export function box(w, h, d, m, x = 0, y = 0, z = 0) {
  const g = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), typeof m === 'number' ? mat(m) : m);
  g.position.set(x, y + h / 2, z); g.castShadow = g.receiveShadow = true; return g;
}
function facadeTexture(floors, bays, opts = {}) {
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 512;
  const c = cv.getContext('2d'); c.fillStyle = '#e8e4dc'; c.fillRect(0, 0, 512, 512);
  const fh = 512 / floors, bw = 512 / bays;
  for (let f = 0; f < floors; f++) {
    c.fillStyle = 'rgba(0,0,0,0.05)'; c.fillRect(0, f * fh + fh - 6, 512, 4);            // cornice lines
    for (let b = 0; b < bays; b++) {
      const x = b * bw + bw * 0.28, y = f * fh + fh * (opts.arched && f === floors - 1 ? 0.18 : 0.25), w = bw * 0.44, h = fh * 0.52;
      c.fillStyle = '#5d6670'; c.fillRect(x, y, w, h);
      c.fillStyle = 'rgba(255,255,255,0.18)'; c.fillRect(x, y, w, h * 0.18);
      c.strokeStyle = '#cfc9bd'; c.lineWidth = 3; c.strokeRect(x - 2, y - 2, w + 4, h + 4);
    }
  }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
// A classical building wing: walls with window rows and a mansard roof.
export function wing({ w = 60, d = 14, h = 14, floors = 3, roof = 'mansard', bays } = {}) {
  const g = new THREE.Group();
  const tex = facadeTexture(floors, 1);
  tex.wrapS = THREE.RepeatWrapping; tex.repeat.set(bays || Math.round(w / 5), 1);
  const texD = tex.clone(); texD.repeat.set(Math.max(1, Math.round(d / 5)), 1); texD.needsUpdate = true;
  const side = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95 }), end = new THREE.MeshStandardMaterial({ map: texD, roughness: 0.95 });
  const top = mat(C.clay2);
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [end, end, top, top, side, side]);
  body.position.y = h / 2; body.castShadow = body.receiveShadow = true; g.add(body);
  if (roof === 'mansard') {
    const rh = h * 0.32, inset = Math.min(d * 0.22, 3);
    const shape = new THREE.Shape(); shape.moveTo(-d / 2, 0); shape.lineTo(d / 2, 0); shape.lineTo(d / 2 - inset, rh); shape.lineTo(-d / 2 + inset, rh); shape.lineTo(-d / 2, 0);
    const geo = new THREE.ExtrudeGeometry(shape, { depth: w, bevelEnabled: false }); geo.translate(0, 0, -w / 2); geo.rotateY(Math.PI / 2);
    const r = new THREE.Mesh(geo, mat(C.roof, { roughness: 0.8 })); r.position.y = h; r.castShadow = r.receiveShadow = true; g.add(r);
    for (let i = -w / 2 + 3; i < w / 2 - 2; i += 6) {                                   // dormers
      for (const s of [-1, 1]) { const dm = box(1.6, 1.8, 1.2, C.clay, i, h + rh * 0.25, s * (d / 2 - inset * 0.55)); g.add(dm); }
    }
  } else { g.add(box(w + 0.6, 0.6, d + 0.6, C.clay2, 0, h, 0)); }
  g.userData.size = { w, d, h };
  return g;
}
export function pavilion(s = 18, h = 20) {                                                // corner pavilion with a dome-ish roof
  const g = wing({ w: s, d: s, h, floors: 3, roof: 'flat' });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(s * 0.42, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mat(C.roof, { roughness: 0.75 }));
  dome.scale.y = 0.8; dome.position.y = h + 0.6; dome.castShadow = true; g.add(dome); return g;
}
export function tree(x, z, s = 1, r = Math.random) {
  const g = new THREE.Group();
  g.add(box(0.5 * s, 3 * s, 0.5 * s, C.dark, 0, 0, 0));
  const crown = new THREE.Mesh(new THREE.IcosahedronGeometry(2.6 * s, 1), mat(C.tree, { flatShading: true }));
  crown.position.y = 4.4 * s; crown.scale.y = 1.15; crown.rotation.y = r() * 3; crown.castShadow = true; g.add(crown);
  g.position.set(x, 0, z); return g;
}
let _cityMats = null;
function cityMats() {
  if (_cityMats) return _cityMats;
  const t = facadeTexture(4, 1); t.wrapS = THREE.RepeatWrapping; t.repeat.set(5, 1);
  const side = new THREE.MeshStandardMaterial({ map: t, roughness: 0.95 });
  return (_cityMats = [side, side, mat(C.clay2), mat(C.clay2), side, side]);
}
// Generic city blocks around a clear centre (for aerial shots).
export function city({ seed = 7, size = 900, clear = 170, river = true } = {}) {
  const g = new THREE.Group(), r = rng(seed);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(size * 2, size * 2), mat(C.road)); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; g.add(ground);
  if (river) { const rv = new THREE.Mesh(new THREE.PlaneGeometry(size * 2, 70), mat(C.water, { roughness: 0.35 })); rv.rotation.x = -Math.PI / 2; rv.position.set(0, 0.05, 210); g.add(rv); }
  const step = 62;
  for (let x = -size; x < size; x += step) for (let z = -size; z < size; z += step) {
    if (Math.abs(x) < clear && z > -clear && z < 150) continue;                             // keep the centre open
    if (river && z > 160 && z < 260) continue;
    const bw = step - 14, bd = step - 14, hh = 10 + r() * 14;
    const blk = box(bw, 0.4, bd, C.pave, x, 0, z); g.add(blk);
    const rows = 2;
    for (let i = 0; i < rows; i++) {
      const bh = hh * (0.8 + r() * 0.4), bx = x - bw / 2 + (i + 0.5) * bw / rows;
      const b = new THREE.Mesh(new THREE.BoxGeometry(bw / rows - 2, bh, bd - 4), cityMats());
      b.position.set(bx, 0.4 + bh / 2, z); b.castShadow = b.receiveShadow = true; g.add(b);
      g.add(box(bw / rows - 4, 2.2, bd - 7, r() > 0.25 ? C.roof : C.clay2, bx, 0.4 + bh, z));        // grey roof cap
    }
    if (r() > 0.7) g.add(tree(x + (r() - 0.5) * 20, z + bd / 2 + 4, 1, r));
  }
  return g;
}

// ---------------------------------------------------------------- people (jointed mannequins, readable at a distance)
export function person({ vest = C.hivis, body = C.dark, head = C.skin, helmet = false } = {}) {
  const P = new THREE.Group(); const j = {};
  const limb = (len, rad, m) => { const g = new THREE.Group(); const c = new THREE.Mesh(new THREE.CapsuleGeometry(rad, len - rad * 2, 4, 8), mat(m)); c.position.y = -len / 2; c.castShadow = true; g.add(c); return g; };
  const hips = new THREE.Group(); hips.position.y = 0.95; P.add(hips);
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 0.42, 4, 10), mat(vest)); torso.position.y = 0.33; torso.castShadow = true; hips.add(torso);
  const chest = new THREE.Group(); chest.position.y = 0.6; hips.add(chest);
  const hd = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 12), mat(head)); hd.position.y = 0.2; hd.castShadow = true; chest.add(hd); j.head = hd;
  if (helmet) { const hm = new THREE.Mesh(new THREE.SphereGeometry(0.145, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), mat(C.white)); hm.position.y = 0.22; chest.add(hm); }
  for (const s of ['L', 'R']) {
    const sx = s === 'L' ? -1 : 1;
    const sh = limb(0.3, 0.06, vest); sh.position.set(0.25 * sx, 0, 0); chest.add(sh);
    const el = limb(0.28, 0.055, body); el.position.y = -0.3; sh.add(el);
    const hip = limb(0.45, 0.08, body); hip.position.set(0.1 * sx, 0, 0); hips.add(hip);
    const kn = limb(0.45, 0.07, body); kn.position.y = -0.45; hip.add(kn);
    j['sh' + s] = sh; j['el' + s] = el; j['hip' + s] = hip; j['kn' + s] = kn;
  }
  P.userData = { j, hips };
  return P;
}
// pose a person: walk phase p (radians), amount a (0 still .. 1 walk, 1.6 run)
export function walkPose(P, p, a = 1) {
  const { j, hips } = P.userData, s = Math.sin(p);
  j.hipL.rotation.x = 0.55 * a * s; j.hipR.rotation.x = -0.55 * a * s;
  j.knL.rotation.x = 0.8 * a * Math.max(0, -Math.sin(p + 0.6)); j.knR.rotation.x = 0.8 * a * Math.max(0, Math.sin(p + 0.6));
  j.shL.rotation.x = -0.45 * a * s; j.shR.rotation.x = 0.45 * a * s; j.elL.rotation.x = j.elR.rotation.x = -0.35 * a;
  hips.position.y = 0.95 + 0.03 * a * Math.abs(Math.cos(p));
}

// ---------------------------------------------------------------- vehicles
export function liftTruck(L = 14) {
  const g = new THREE.Group();
  g.add(box(7.5, 1.1, 2.4, C.clay2, 0, 0.6, 0));                          // chassis
  g.add(box(2.2, 2.0, 2.4, C.white, 2.8, 1.7, 0));                         // cab
  g.add(box(0.1, 0.9, 2.0, mat(C.glass, { roughness: 0.2 }), 3.92, 2.5, 0));
  for (const x of [-2.4, 2.6]) for (const z of [-1.25, 1.25]) {
    const w = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.4, 16), mat(C.dark)); w.rotation.x = Math.PI / 2; w.position.set(x, 0.55, z); w.castShadow = true; g.add(w);
  }
  const pivot = new THREE.Group(); pivot.position.set(-2.5, 1.9, 0); g.add(pivot);
  const boom = box(1, 0.5, 0.5, C.hivis); boom.scale.set(L, 1, 1); boom.position.set(L / 2, -0.25, 0); pivot.add(boom);   // arm along +x
  const tip = new THREE.Group(); tip.position.set(L, 0, 0); pivot.add(tip);
  const basket = new THREE.Group(); tip.add(basket);
  basket.add(box(1.8, 1.1, 1.4, mat(C.hivis, { transparent: true, opacity: 0.85 }), 0, -1.1, 0));
  g.userData = { pivot, tip, basket };
  return g;
}
export function setBoom(truck, ang) {                    // ang radians up from horizontal; basket stays level
  const { pivot, basket } = truck.userData; pivot.rotation.z = ang; basket.rotation.z = -ang;
}
export function scooter(color = C.white) {
  const g = new THREE.Group();
  g.add(box(1.4, 0.35, 0.4, color, 0, 0.35, 0)); g.add(box(0.25, 0.9, 0.3, color, 0.6, 0.35, 0)); g.add(box(0.5, 0.2, 0.35, C.dark, -0.2, 0.75, 0));
  for (const x of [-0.55, 0.65]) { const w = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.08, 8, 16), mat(C.dark)); w.position.set(x, 0.3, 0); w.castShadow = true; g.add(w); }
  return g;
}
export function displayCase() {
  const g = new THREE.Group();
  g.add(box(1.6, 0.9, 0.9, C.clay2));
  const gl = box(1.5, 0.6, 0.8, mat(C.glass, { transparent: true, opacity: 0.35, roughness: 0.05 }), 0, 0.9, 0); gl.castShadow = false; g.add(gl);
  for (let i = 0; i < 3; i++) { const j = new THREE.Mesh(new THREE.OctahedronGeometry(0.08), mat(0xe6d18a, { metalness: 0.6, roughness: 0.3 })); j.position.set(-0.45 + i * 0.45, 1.05, 0); g.add(j); }
  g.userData.glass = gl; return g;
}

// ---------------------------------------------------------------- the document: renderer, look, shots, overlay
export function createDoc({ duration, fps = 30, sky = [0xd7dce0, 0xf1efea], fog = [1100, 3200] }) {
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H; document.getElementById('stage').appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false); renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(sky[1]); scene.fog = new THREE.Fog(sky[1], fog[0], fog[1]);
  const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 4000);
  const hemi = new THREE.HemisphereLight(0xffffff, 0xb9b2a6, 1.6); scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff3e0, 2.4); sun.position.set(-220, 380, 160); sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096); Object.assign(sun.shadow.camera, { left: -420, right: 420, top: 420, bottom: -420, near: 10, far: 1400 });
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.4; sun.shadow.radius = 4; scene.add(sun); scene.add(sun.target);
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const ao = new GTAOPass(scene, camera, W, H); ao.blendIntensity = 0.85; composer.addPass(ao);
  composer.addPass(new OutputPass());
  const overlay = document.getElementById('overlay');
  const labels = [];
  const shots = [];
  let current = null;
  const D = {
    THREE, scene, camera, renderer, sun, hemi, overlay, duration, fps,
    add(o) { scene.add(o); return o; },
    shot(from, to, s) { shots.push(Object.assign({ from, to }, s)); return D; },
    // camera move: keys [{t: 0..1, pos:[x,y,z], look:[x,y,z]}], eased through the shot
    cam(keys, u, ease = (x) => x * x * (3 - 2 * x)) {
      const k = ease(Math.min(1, Math.max(0, u)));
      const P = new THREE.CatmullRomCurve3(keys.map(q => new THREE.Vector3(...q.pos)));
      const L = new THREE.CatmullRomCurve3(keys.map(q => new THREE.Vector3(...q.look)));
      camera.position.copy(P.getPoint(k)); camera.lookAt(L.getPoint(k));
    },
    // label pinned to a 3D point: a dot, a leader line and a tag; style 'red' or 'dark'
    label(text, at, { dx = 140, dy = -110, style = 'red' } = {}) {
      const el = document.createElement('div'); el.className = 'lab ' + style;
      el.innerHTML = `<svg class="ln"><line/></svg><span class="dot"></span><span class="tag">${text}</span>`; overlay.appendChild(el);
      const L = { el, at: new THREE.Vector3(...at), dx, dy, show: 0 }; labels.push(L); return L;
    },
    hud(html) { const el = document.getElementById('hud'); el.innerHTML = html; },
    caption(html) { const el = document.getElementById('cap'); el.innerHTML = html; },
    done() {
      document.body.dataset.duration = duration; document.body.dataset.width = W; document.body.dataset.height = H;
      window.__timelines = { doc: { seek: (t) => D.render(t) } };
      D.render(0);
    },
    render(t) {
      const s = shots.find(x => t >= x.from && t < x.to) || shots[shots.length - 1];
      if (s !== current) { labels.forEach(l => { l.show = 0; }); D.hud(''); D.caption(''); if (s.setup) s.setup(); current = s; }
      if (s.update) s.update(t - s.from, t);
      camera.updateMatrixWorld();
      for (const l of labels) {
        const p = l.at.clone().project(camera), x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H;
        l.el.style.opacity = l.show; l.el.style.transform = `translate(${x}px,${y}px)`;
        const ln = l.el.querySelector('line'); ln.setAttribute('x1', 0); ln.setAttribute('y1', 0); ln.setAttribute('x2', l.dx); ln.setAttribute('y2', l.dy);
        const tg = l.el.querySelector('.tag'); tg.style.left = l.dx + 'px'; tg.style.top = l.dy + 'px';
      }
      composer.render();
      // film grain: deterministic per frame
      const gc = document.getElementById('grain'), g = gc.getContext('2d'), id = g.createImageData(gc.width, gc.height), r = rng(Math.floor(t * fps) + 1);
      for (let i = 0; i < id.data.length; i += 4) { const v = r() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 22; }
      g.putImageData(id, 0, 0);
    },
  };
  return D;
}
