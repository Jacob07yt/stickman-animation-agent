// Quiklee 3D reconstruction engine v2: photographic lighting, real animated characters, detailed architecture.
//
//   const D = await createDoc2({ duration: 24, hdr: 'venice_sunset_1k' });
//   const thief = await D.actor('Soldier', { vest: true });          // skeletal character with Idle/Walk/Run
//   thief.clips([[0, 'Walk'], [3, 'Idle']]);                         // clip timeline (cross-fades 0.3 s)
//   thief.path([[0, [x, z], yaw], [3, [x2, z2], yaw2]]);             // position/heading keyframes
//   D.shot(a, b, { setup, update(lt, t), dof: { focus: 12, aperture: 0.002 } });
//   D.done();
// Builders: stoneWing, domePavilion, cityBlocks, streetLamp, car, liftTruck2, scooter2, galleryHall, shards.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export { THREE };
export const W = 1920, H = 1080;
const VENDOR = '../../assets/vendor/';

export const C = {
  stone: 0xe6dccb, stone2: 0xd8ccb8, zinc: 0x6f7378, asphalt: 0x6d7073, kerb: 0xbdb7ac, pave: 0xcfc8bb,
  water: 0x6f8b96, leaf: 0x6f8452, hivis: 0xf2c230, red: 0xd23b2c, white: 0xffffff, dark: 0x2b2f35,
  glass: 0x1f2a33, gold: 0xc9a54e, wallRed: 0x7a2c27, paper: 0xf4f1ea, blueprint: 0x2f6fb0,
};
export function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const cache = {};
export function std(color, o = {}) {
  const k = color + JSON.stringify(o);
  return cache[k] || (cache[k] = new THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.85, metalness: 0 }, o)));
}
function shadowed(m) { m.castShadow = m.receiveShadow = true; return m; }
export function box(w, h, d, m, x = 0, y = 0, z = 0) {
  const g = shadowed(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), typeof m === 'number' ? std(m) : m)); g.position.set(x, y + h / 2, z); return g;
}
export function rbox(w, h, d, r, m, x = 0, y = 0, z = 0) {
  const g = shadowed(new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, r), typeof m === 'number' ? std(m) : m)); g.position.set(x, y + h / 2, z); return g;
}

// ---------------------------------------------------------------- procedural textures
function canvasTex(w, h, draw, repeat = [1, 1], srgb = true) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
}
function noise(c, w, h, amt, seed) { const r = rng(seed), id = c.getImageData(0, 0, w, h);
  for (let i = 0; i < id.data.length; i += 4) { const v = (r() - 0.5) * amt; id.data[i] += v; id.data[i + 1] += v; id.data[i + 2] += v; } c.putImageData(id, 0, 0); }
let STONE = null;
export function stoneMat() {               // ashlar limestone: soft blocks, grain, slight colour drift
  if (STONE) return STONE;
  const map = canvasTex(512, 512, (c, w, h) => {
    c.fillStyle = '#e4d9c6'; c.fillRect(0, 0, w, h); const r = rng(5);
    for (let y = 0; y < h; y += 32) for (let x = (y / 32) % 2 ? -48 : 0; x < w; x += 96) {
      c.fillStyle = `hsl(36,${18 + r() * 8}%,${82 + r() * 6}%)`; c.fillRect(x + 1, y + 1, 94, 30); }
    c.strokeStyle = 'rgba(120,105,85,0.35)'; c.lineWidth = 1.5;
    for (let y = 0; y <= h; y += 32) { c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); }
    noise(c, w, h, 14, 9);
  }, [1, 1]);
  return (STONE = new THREE.MeshStandardMaterial({ map, roughness: 0.9 }));
}
const ZINC = () => std(C.zinc, { roughness: 0.62, metalness: 0.25 });
const GLASS = () => std(C.glass, { roughness: 0.08, metalness: 0.9, envMapIntensity: 1.4 });

// ---------------------------------------------------------------- architecture
// A classical wing: rusticated ground floor, cornices, pilasters, framed windows with reflective glass, zinc mansard + dormers.
export function stoneWing({ w = 120, d = 22, floors = 3, fh = 6, bay = 4.6, roof = true } = {}) {
  const g = new THREE.Group(), h = floors * fh, st = stoneMat();
  const tex = st.map.clone(); tex.repeat.set(w / 14, h / 14); tex.needsUpdate = true;
  const texD = st.map.clone(); texD.repeat.set(d / 14, h / 14); texD.needsUpdate = true;
  const mS = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.9 }), mD = new THREE.MeshStandardMaterial({ map: texD, roughness: 0.9 });
  const body = shadowed(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [mD, mD, std(C.stone2), std(C.stone2), mS, mS])); body.position.y = h / 2; g.add(body);
  g.add(box(w + 0.5, fh * 0.92, d + 0.5, std(0xd6c9b3, { roughness: 0.95 }), 0, 0, 0));                    // rusticated base
  for (let f = 1; f <= floors; f++) g.add(box(w + 1.2, 0.45, d + 1.2, std(0xeee5d4), 0, f * fh - 0.45, 0)); // cornices
  g.add(box(w + 1.8, 0.9, d + 1.8, std(0xeee5d4), 0, h - 0.2, 0));                                          // main cornice
  // windows on the long faces: surround + glass + sill (instanced)
  const nb = Math.floor(w / bay), sides = [1, -1], cnt = nb * floors * 2;
  const surround = new THREE.InstancedMesh(new THREE.BoxGeometry(1.9, 3.3, 0.35), std(0xf1e9da), cnt);
  const glass = new THREE.InstancedMesh(new THREE.BoxGeometry(1.5, 2.9, 0.1), GLASS(), cnt);
  const pil = new THREE.InstancedMesh(new THREE.BoxGeometry(0.7, h - fh, 0.4), std(0xece3d2), (nb + 1) * 2);
  const M = new THREE.Matrix4(); let i = 0, p = 0;
  for (const s of sides) {
    for (let b = 0; b <= nb; b++) { const x = -w / 2 + (b + 0.5) * (w / nb) - w / nb / 2; M.makeTranslation(x, fh + (h - fh) / 2, s * (d / 2 + 0.2)); pil.setMatrixAt(p++, M); }
    for (let b = 0; b < nb; b++) for (let f = 0; f < floors; f++) {
      const x = -w / 2 + (b + 0.5) * (w / nb), y = f * fh + fh * 0.52, z = s * (d / 2 + 0.12);
      M.makeTranslation(x, y, z); surround.setMatrixAt(i, M); M.makeTranslation(x, y, z + s * 0.14); glass.setMatrixAt(i, M); i++;
    }
  }
  for (const m of [surround, glass, pil]) { m.castShadow = true; m.receiveShadow = true; g.add(m); }
  if (roof) {
    const rh = fh * 0.9, inset = 3.2, sh = new THREE.Shape();
    sh.moveTo(-d / 2, 0); sh.lineTo(d / 2, 0); sh.lineTo(d / 2 - inset, rh); sh.lineTo(-d / 2 + inset, rh); sh.closePath();
    const geo = new THREE.ExtrudeGeometry(sh, { depth: w, bevelEnabled: false }); geo.translate(0, 0, -w / 2); geo.rotateY(Math.PI / 2);
    const r = shadowed(new THREE.Mesh(geo, ZINC())); r.position.y = h + 0.7; g.add(r);
    const dorm = new THREE.InstancedMesh(new THREE.BoxGeometry(1.8, 2.2, 1.6), std(0xeee5d4), nb * 2), dgl = new THREE.InstancedMesh(new THREE.BoxGeometry(1.0, 1.4, 0.1), GLASS(), nb * 2);
    let k = 0; for (const s of sides) for (let b = 0; b < nb; b++) { const x = -w / 2 + (b + 0.5) * (w / nb);
      M.makeTranslation(x, h + 0.7 + rh * 0.35, s * (d / 2 - inset * 0.55)); dorm.setMatrixAt(k, M); M.makeTranslation(x, h + 0.7 + rh * 0.35, s * (d / 2 - inset * 0.55 + 0.82)); dgl.setMatrixAt(k++, M); }
    for (const m of [dorm, dgl]) { m.castShadow = true; g.add(m); }
    for (let x = -w / 2 + 8; x < w / 2; x += 22) g.add(box(1.2, 2.4, 2.2, std(0xd2c5ae), x, h + 0.7 + rh, 0));   // chimneys
  }
  g.userData.size = { w, d, h }; return g;
}
export function domePavilion(s = 30, floors = 4, fh = 6) {
  const g = stoneWing({ w: s, d: s, floors, fh, bay: 5, roof: false }); const h = floors * fh;
  const drum = shadowed(new THREE.Mesh(new THREE.CylinderGeometry(s * 0.36, s * 0.38, 4, 32), std(0xeee5d4))); drum.position.y = h + 2.5; g.add(drum);
  const dome = shadowed(new THREE.Mesh(new THREE.SphereGeometry(s * 0.36, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), ZINC())); dome.scale.y = 0.9; dome.position.y = h + 4.5; g.add(dome);
  const lan = shadowed(new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.4, 3, 12), std(0xeee5d4))); lan.position.y = h + 4.5 + s * 0.32 + 1.5; g.add(lan);
  return g;
}
// Paris-style perimeter blocks with textured facades, zinc roofs and chimneys; streets with kerbs and lamps.
export function cityBlocks({ seed = 3, size = 1100, clear = [-190, 190, -150, 140], river = [180, 280] } = {}) {
  const g = new THREE.Group(), r = rng(seed);
  const ground = shadowed(new THREE.Mesh(new THREE.PlaneGeometry(size * 3, size * 3), std(C.asphalt, { roughness: 0.95 }))); ground.rotation.x = -Math.PI / 2; g.add(ground);
  if (river) { const rv = new THREE.Mesh(new THREE.PlaneGeometry(size * 3, river[1] - river[0]), std(C.water, { roughness: 0.15, metalness: 0.3 }));
    rv.rotation.x = -Math.PI / 2; rv.position.set(0, -0.6, (river[0] + river[1]) / 2); g.add(rv);
    for (const z of river) g.add(box(size * 3, 1.2, 3, C.kerb, 0, -0.8, z)); }
  const fac = canvasTex(256, 256, (c, w, h) => {
    c.fillStyle = '#e2d7c4'; c.fillRect(0, 0, w, h); const rr = rng(2);
    for (let f = 0; f < 5; f++) for (let b = 0; b < 4; b++) {
      const x = b * 64 + 18, y = f * 51 + 12; c.fillStyle = rr() > 0.82 ? '#9aa6ad' : '#3d4650'; c.fillRect(x, y, 28, 30);
      c.fillStyle = '#c9bea9'; c.fillRect(x - 3, y + 31, 34, 3); if (f === 1) { c.fillStyle = '#2c3035'; c.fillRect(x - 4, y + 34, 36, 2); } }
    noise(c, w, h, 10, 4);
  }, [1, 1]);
  const facM = [], roofM = ZINC();
  for (let v = 0; v < 4; v++) { const t = fac.clone(); t.needsUpdate = true; facM.push(new THREE.MeshStandardMaterial({ map: t, roughness: 0.92, color: new THREE.Color().setHSL(0.09, 0.15 + v * 0.04, 0.86 + v * 0.02) })); }
  const step = 64, lampsAt = [];
  for (let x = -size; x < size; x += step) for (let z = -size; z < size; z += step) {
    if (x > clear[0] && x < clear[1] && z > clear[2] && z < clear[3]) continue;
    if (river && z + step / 2 > river[0] - 6 && z - step / 2 < river[1] + 6) continue;
    const bw = step - 16, bd = step - 16;
    g.add(box(bw + 4, 0.25, bd + 4, C.pave, x, 0, z));                                             // pavement
    const parts = 2 + Math.floor(r() * 2);
    for (let i = 0; i < parts; i++) {
      const pw = bw / parts, bh = 16 + r() * 8, bx = x - bw / 2 + (i + 0.5) * pw, m = facM[Math.floor(r() * 4)];
      const t = m.map; const geo = new THREE.BoxGeometry(pw - 0.4, bh, bd);
      const uv = geo.attributes.uv; for (let k = 0; k < uv.count; k++) uv.setXY(k, uv.getX(k) * (pw / 16), uv.getY(k) * (bh / 18)); t.needsUpdate = true;
      const b = shadowed(new THREE.Mesh(geo, m)); b.position.set(bx, bh / 2 + 0.25, z); g.add(b);
      const rf = shadowed(new THREE.Mesh(new THREE.BoxGeometry(pw - 2.4, 3.2, bd - 2.4), roofM)); rf.position.set(bx, bh + 1.85, z); g.add(rf);
      if (r() > 0.4) g.add(box(0.9, 2.2, 3.5, 0xc9bca6, bx + (r() - 0.5) * pw * 0.6, bh + 2.5, z + (r() - 0.5) * 10));
    }
  }
  return g;
}
export function streetLamp(x, z) {
  const g = new THREE.Group(); const pole = std(0x23272b, { roughness: 0.5, metalness: 0.6 });
  g.add(box(0.18, 4.6, 0.18, pole)); g.add(box(0.5, 0.4, 0.5, pole, 0, 0, 0));
  const lan = shadowed(new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.18, 0.7, 6), std(0xfff1cf, { emissive: 0xffe1a0, emissiveIntensity: 0.4 }))); lan.position.y = 4.9; g.add(lan);
  g.position.set(x, 0, z); return g;
}
export function tree2(x, z, s = 1, seed = 1) {
  const g = new THREE.Group(), r = rng(seed);
  g.add(box(0.35 * s, 3.2 * s, 0.35 * s, std(0x4b3f33)));
  for (let i = 0; i < 5; i++) { const c = shadowed(new THREE.Mesh(new THREE.IcosahedronGeometry((1.5 + r()) * s, 2), std(C.leaf, { roughness: 1 })));
    c.position.set((r() - 0.5) * 2.2 * s, (4 + r() * 1.6) * s, (r() - 0.5) * 2.2 * s); g.add(c); }
  g.position.set(x, 0, z); return g;
}
const PAINTS = [0x2f3a45, 0x8a8f94, 0xe7e3dc, 0x5b2a2a, 0x334a5e, 0x1e1f22];
export function car(color) {
  const g = new THREE.Group(); color = color ?? PAINTS[0];
  const paint = std(color, { roughness: 0.25, metalness: 0.6 });
  g.add(rbox(4.3, 0.9, 1.8, 0.25, paint, 0, 0.35, 0)); g.add(rbox(2.4, 0.75, 1.65, 0.3, GLASS(), -0.2, 1.1, 0));
  for (const x of [-1.4, 1.4]) for (const z of [-0.85, 0.85]) { const w = shadowed(new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.28, 18), std(0x141516))); w.rotation.x = Math.PI / 2; w.position.set(x, 0.36, z); g.add(w); }
  g.add(box(0.05, 0.18, 1.3, std(0xfff6dd, { emissive: 0xfff0c8, emissiveIntensity: 0.3 }), 2.16, 0.65, 0));
  return g;
}
export function liftTruck2(L = 14) {
  const g = new THREE.Group(), white = std(0xeceae4, { roughness: 0.35, metalness: 0.2 }), yel = std(C.hivis, { roughness: 0.4, metalness: 0.2 });
  g.add(box(7.6, 0.5, 2.4, std(0x2a2d31), 0, 0.55, 0));                                              // chassis
  g.add(box(5.2, 0.9, 2.4, white, -1.1, 1.05, 0));                                                    // bed
  g.add(rbox(2.3, 2.1, 2.4, 0.25, white, 2.75, 0.9, 0)); g.add(rbox(0.2, 0.95, 2.1, 0.08, GLASS(), 3.86, 1.85, 0));
  g.add(box(0.15, 0.4, 0.15, std(0x2a2d31), 3.5, 2.1, 1.3)); g.add(box(0.15, 0.4, 0.15, std(0x2a2d31), 3.5, 2.1, -1.3));
  for (const x of [-2.5, -0.9, 2.6]) for (const z of [-1.2, 1.2]) { const w = shadowed(new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.45, 20), std(0x141516))); w.rotation.x = Math.PI / 2; w.position.set(x, 0.55, z); w.userData.wheel = 1; g.add(w); }
  for (const x of [-3.3, 1.2]) for (const z of [-1.5, 1.5]) g.add(box(0.25, 0.6, 0.25, yel, x, 0.15, z));   // outriggers
  const turret = box(1.4, 0.8, 1.4, yel, -2.6, 1.5, 0); g.add(turret);
  const pivot = new THREE.Group(); pivot.position.set(-2.6, 2.6, 0); g.add(pivot);
  const a = box(1, 0.55, 0.55, yel); a.scale.x = L * 0.55; a.position.set(L * 0.275, -0.27, 0); pivot.add(a);
  const b = box(1, 0.4, 0.4, std(0xd9d6cf, { metalness: 0.5, roughness: 0.3 })); b.scale.x = L * 0.5; b.position.set(L * 0.72, -0.2, 0); pivot.add(b);
  for (let i = 0; i < 6; i++) pivot.add(box(0.12, 0.58, 0.58, std(0x1b1b1b), 0.8 + i * L * 0.08, -0.29, 0));
  const tip = new THREE.Group(); tip.position.set(L, 0, 0); pivot.add(tip); const basket = new THREE.Group(); tip.add(basket);
  basket.add(box(1.9, 0.12, 1.4, std(0x2a2d31), 0, -1.3, 0));
  for (const [x, z, w, d] of [[0, 0.65, 1.9, 0.08], [0, -0.65, 1.9, 0.08], [0.9, 0, 0.08, 1.4], [-0.9, 0, 0.08, 1.4]]) basket.add(box(w, 0.08, d, yel, x, -0.3, z));
  for (const [x, z] of [[0.9, 0.65], [-0.9, 0.65], [0.9, -0.65], [-0.9, -0.65]]) basket.add(box(0.07, 1.0, 0.07, yel, x, -1.2, z));
  g.userData = { pivot, basket, wheels: g.children.filter(c => c.userData.wheel) }; return g;
}
export function setBoom2(t, ang) { t.userData.pivot.rotation.z = ang; t.userData.basket.rotation.z = -ang; }
export function scooter2(color = 0xe7e3dc) {
  const g = new THREE.Group(), paint = std(color, { roughness: 0.3, metalness: 0.4 });
  g.add(rbox(1.5, 0.45, 0.5, 0.18, paint, 0, 0.3, 0)); g.add(rbox(0.35, 1.0, 0.42, 0.12, paint, 0.62, 0.35, 0));
  g.add(rbox(0.75, 0.16, 0.42, 0.07, std(0x1c1c1c), -0.25, 0.8, 0)); g.add(box(0.06, 0.06, 0.7, std(0x1c1c1c), 0.72, 1.35, 0));
  for (const x of [-0.55, 0.62]) { const w = shadowed(new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.09, 10, 20), std(0x141516))); w.position.set(x, 0.3, 0); g.add(w); }
  return g;
}

// ---------------------------------------------------------------- the document
export async function createDoc2({ duration, fps = 30, hdr = 'venice_sunset_1k', exposure = 1.0, sun = [-260, 300, 220], sunColor = 0xffe0b8, fog = [900, 3400] }) {
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H; document.getElementById('stage').appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false); renderer.setPixelRatio(1); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = exposure;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(35, W / H, 0.1, 6000);
  const pm = new THREE.PMREMGenerator(renderer);
  const env = await new RGBELoader().loadAsync(VENDOR + hdr + '.hdr'); env.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = pm.fromEquirectangular(env).texture; scene.environmentIntensity = 0.75; scene.background = env; scene.backgroundBlurriness = 0.35; scene.backgroundIntensity = 0.9;
  scene.fog = new THREE.Fog(0xd9cfc2, fog[0], fog[1]);
  const sunL = new THREE.DirectionalLight(sunColor, 3.0); sunL.position.set(...sun); sunL.castShadow = true;
  sunL.shadow.mapSize.set(4096, 4096); Object.assign(sunL.shadow.camera, { left: -300, right: 300, top: 300, bottom: -300, near: 10, far: 1500 });
  sunL.shadow.bias = -0.0003; sunL.shadow.normalBias = 0.3; scene.add(sunL, sunL.target);
  const composer = new EffectComposer(renderer); composer.addPass(new RenderPass(scene, camera));
  const ao = new GTAOPass(scene, camera, W, H); ao.blendIntensity = 0.9; composer.addPass(ao);
  const bokeh = new BokehPass(scene, camera, { focus: 20, aperture: 0.0008, maxblur: 0.006 }); bokeh.enabled = false; composer.addPass(bokeh);
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 0.22, 0.6, 0.9));
  composer.addPass(new OutputPass());
  const loader = new GLTFLoader(), gltfs = {}, actors = [], labels = [], shots = [];
  let current = null;
  const overlay = document.getElementById('overlay');
  const D = {
    THREE, scene, camera, renderer, sun: sunL, duration, fps,
    add(o) { scene.add(o); return o; },
    // shadow box follows the action: centre it where the shot is
    shadowAt(x, z, r = 300) { sunL.target.position.set(x, 0, z); sunL.position.set(x + sun[0], sun[1], z + sun[2]);
      Object.assign(sunL.shadow.camera, { left: -r, right: r, top: r, bottom: -r }); sunL.shadow.camera.updateProjectionMatrix(); },
    async actor(name, { vest = false, tint = null, height = 1.78 } = {}) {
      if (!gltfs[name]) gltfs[name] = await loader.loadAsync(VENDOR + name + '.glb');
      const src = gltfs[name], obj = SkeletonUtils.clone(src.scene);
      obj.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
        if (tint !== null && !/Joints/i.test(o.material.name)) { o.material = o.material.clone(); o.material.color = new THREE.Color(tint); o.material.roughness = 0.6; } } });
      // size from the skeleton (a skinned mesh's bounding box ignores the bones): head-top is ~1.12x the bone span
      obj.updateMatrixWorld(true); let lo = Infinity, hi = -Infinity; const v3 = new THREE.Vector3();
      obj.traverse(o => { if (o.isBone) { o.getWorldPosition(v3); lo = Math.min(lo, v3.y); hi = Math.max(hi, v3.y); } });
      const s = height / ((hi - lo) * 1.12); obj.scale.setScalar(s); obj.position.y = -lo * s;
      const grp = new THREE.Group(); grp.add(obj); scene.add(grp);
      if (vest) {                                                     // hi-vis vest with reflective bands on the chest bone
        let spine = null; obj.traverse(o => { if (o.isBone && /Spine2$/i.test(o.name)) spine = o; });
        if (spine) { obj.updateMatrixWorld(true); const ws = new THREE.Vector3(); spine.getWorldScale(ws);
          const v = new THREE.Group(); v.scale.setScalar(1 / ws.x);
          const vm = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.17, 0.46, 20, 1, true), std(C.hivis, { roughness: 0.55, emissive: 0x3a2c00, side: THREE.DoubleSide }));
          vm.position.y = -0.04; vm.scale.z = 0.72; v.add(vm);
          for (const y of [-0.12, 0.05]) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.195, 0.18, 0.035, 20, 1, true), std(0xd9dde0, { metalness: 0.8, roughness: 0.2, side: THREE.DoubleSide })); b.position.y = y; b.scale.z = 0.73; v.add(b); }
          spine.add(v); }
      }
      const mixer = new THREE.AnimationMixer(obj), acts = {};
      for (const c of src.animations) { const a = mixer.clipAction(c); a.play(); a.setEffectiveWeight(0); acts[c.name] = a; }
      const A = { group: grp, mixer, acts, seq: [], keys: [], visible: [[0, true]],
        clips(seq) { A.seq = seq.map(([t, name, speed = 1]) => ({ t, name, speed })); return A; },
        path(keys) { A.keys = keys.map(([t, xz, yaw, y = 0]) => ({ t, x: xz[0], z: xz[1], yaw, y })); return A; },
        show(list) { A.visible = list; return A; },
        at(t) {
          const vis = [...A.visible].reverse().find(v => t >= v[0]); grp.visible = vis ? vis[1] : true;
          if (A.keys.length) { let i = A.keys.findIndex(k => k.t > t); if (i < 0) i = A.keys.length; const a = A.keys[Math.max(0, i - 1)], b = A.keys[Math.min(A.keys.length - 1, i)];
            const u = b.t > a.t ? (t - a.t) / (b.t - a.t) : 0, k = Math.min(1, Math.max(0, u));
            grp.position.set(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k, a.z + (b.z - a.z) * k); grp.rotation.y = a.yaw + (b.yaw - a.yaw) * k; }
          for (const n in acts) acts[n].setEffectiveWeight(0);
          let i = A.seq.findIndex(s => s.t > t); if (i < 0) i = A.seq.length; i -= 1;
          if (i >= 0) { const cur = A.seq[i], a = acts[cur.name], fade = Math.min(1, (t - cur.t) / 0.3);
            a.time = ((t - cur.t) * cur.speed) % a.getClip().duration; a.setEffectiveWeight(i > 0 ? fade : 1);
            if (i > 0 && fade < 1) { const pv = A.seq[i - 1], b = acts[pv.name]; b.time = ((t - pv.t) * pv.speed) % b.getClip().duration; b.setEffectiveWeight(1 - fade); } }
          mixer.update(0);
        } };
      actors.push(A); return A;
    },
    shot(from, to, s) { shots.push(Object.assign({ from, to }, s)); return D; },
    cam(keys, u, { ease = (x) => x * x * (3 - 2 * x), shake = 0, t = 0, fov = 35 } = {}) {
      const k = ease(Math.min(1, Math.max(0, u)));
      const P = new THREE.CatmullRomCurve3(keys.map(q => new THREE.Vector3(...q.pos))), L = new THREE.CatmullRomCurve3(keys.map(q => new THREE.Vector3(...q.look)));
      camera.position.copy(P.getPoint(k)); const look = L.getPoint(k);
      if (shake) { look.x += shake * (Math.sin(t * 1.7) + 0.5 * Math.sin(t * 4.1)); look.y += shake * (Math.sin(t * 2.3 + 1) + 0.4 * Math.sin(t * 5.3)); }
      camera.fov = fov; camera.updateProjectionMatrix(); camera.lookAt(look);
    },
    label(text, at, { dx = 140, dy = -110, style = 'red' } = {}) {
      const el = document.createElement('div'); el.className = 'lab ' + style;
      el.innerHTML = `<svg class="ln"><line/></svg><span class="dot"></span><span class="tag">${text}</span>`; overlay.appendChild(el);
      const Lb = { el, at: new THREE.Vector3(...at), dx, dy, show: 0 }; labels.push(Lb); return Lb;
    },
    hud(html) { document.getElementById('hud').innerHTML = html; },
    caption(html) { document.getElementById('cap').innerHTML = html; },
    done() { document.body.dataset.duration = duration; window.__timelines = { doc: { seek: (t) => D.render(t) } }; D.render(0); },
    render(t) {
      const s = shots.find(x => t >= x.from && t < x.to) || shots[shots.length - 1];
      if (s !== current) { labels.forEach(l => { l.show = 0; }); D.hud(''); D.caption(''); bokeh.enabled = !!s.dof;
        if (s.dof) { bokeh.uniforms.focus.value = s.dof.focus; bokeh.uniforms.aperture.value = s.dof.aperture ?? 0.0009; bokeh.uniforms.maxblur.value = s.dof.maxblur ?? 0.007; }
        if (s.setup) s.setup(); current = s; }
      for (const a of actors) a.at(t);
      if (s.update) s.update(t - s.from, t);
      camera.updateMatrixWorld();
      for (const l of labels) {
        const p = l.at.clone().project(camera), x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H;
        l.el.style.opacity = l.show; l.el.style.transform = `translate(${x}px,${y}px)`;
        const ln = l.el.querySelector('line'); ln.setAttribute('x2', l.dx); ln.setAttribute('y2', l.dy);
        const tg = l.el.querySelector('.tag'); tg.style.left = l.dx + 'px'; tg.style.top = l.dy + 'px';
      }
      composer.render();
      const gc = document.getElementById('grain'), g = gc.getContext('2d'), id = g.createImageData(gc.width, gc.height), r = rng(Math.floor(t * fps) + 1);
      for (let i = 0; i < id.data.length; i += 4) { const v = r() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 18; }
      g.putImageData(id, 0, 0);
    },
  };
  return D;
}
