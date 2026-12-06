/* Lavish Furniture & Interior — "Signature Pieces" 3D drop scene
   Procedurally modelled sofa, queen bed, wardrobe and dressing table that fall into place
   (with gravity, bounce, squash and dust) as the visitor scrolls.

   Source file. The site loads the bundled build: assets/js/furniture3d.min.js
   Rebuild:  npx esbuild src/furniture3d.js --bundle --minify --format=esm --outfile=assets/js/furniture3d.min.js
*/
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

/* ------------------------------------------------------------------ */
/* Procedural textures                                                 */
/* ------------------------------------------------------------------ */
function makeNoise(seed = 7) {
  const p = new Uint8Array(512);
  let s = seed;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const perm = Array.from({ length: 256 }, (_, i) => i).sort(() => rnd() - 0.5);
  for (let i = 0; i < 512; i++) p[i] = perm[i & 255];
  const fade = (t) => t * t * (3 - 2 * t);
  const val = (x, y) => {
    const xi = Math.floor(x) & 255, yi = Math.floor(y) & 255;
    const xf = x - Math.floor(x), yf = y - Math.floor(y);
    const a = p[p[xi] + yi] / 255, b = p[p[xi + 1] + yi] / 255;
    const c = p[p[xi] + yi + 1] / 255, d = p[p[xi + 1] + yi + 1] / 255;
    const u = fade(xf), v = fade(yf);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  };
  return (x, y, oct = 4) => {
    let f = 0, amp = 0.5, fr = 1;
    for (let i = 0; i < oct; i++) { f += amp * val(x * fr, y * fr); amp *= 0.5; fr *= 2; }
    return f;
  };
}
const noise = makeNoise(11);

function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

// Sheesham / walnut-like grain
function woodTexture() {
  return canvasTex(512, 512, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    const light = [130, 88, 58], mid = [100, 66, 42], dark = [64, 40, 25];
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const n = noise(x / w * 3, y / h * 30, 4);
        const ring = Math.sin((y / h) * 64 + n * 10) * 0.5 + 0.5;
        const fine = noise(x / w * 70, y / h * 260, 2);
        const t = Math.pow(ring, 1.8) * 0.42 + fine * 0.38 + n * 0.22;
        const k = Math.min(1, Math.max(0, t));
        const c0 = k < 0.5 ? light : mid, c1 = k < 0.5 ? mid : dark;
        const f = k < 0.5 ? k * 2 : (k - 0.5) * 2;
        const i = (y * w + x) * 4;
        img.data[i] = c0[0] + (c1[0] - c0[0]) * f;
        img.data[i + 1] = c0[1] + (c1[1] - c0[1]) * f;
        img.data[i + 2] = c0[2] + (c1[2] - c0[2]) * f;
        img.data[i + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
  });
}

function weaveTexture() {
  return canvasTex(128, 128, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const v = 128 + 50 * Math.sin(x * 1.6) * Math.sin(y * 1.6) + (Math.random() - 0.5) * 60;
      const i = (y * w + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  }, false);
}

// Carved "jali" lattice used on the sofa arm panels (alpha cut-out)
function jaliTexture() {
  return canvasTex(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#000';
    const step = 64;
    for (let y = 0; y < h; y += step) for (let x = 0; x < w; x += step) {
      ctx.beginPath(); ctx.ellipse(x + step / 2, y + step / 2, 20, 26, 0, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.ellipse(x, y, 9, 9, 0, 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = '#fff';
    for (let y = 0; y < h; y += step) for (let x = 0; x < w; x += step) {
      ctx.beginPath(); ctx.ellipse(x + step / 2, y + step / 2, 6, 9, 0, 0, Math.PI * 2); ctx.fill();
    }
  }, false);
}

function rugTexture() {
  return canvasTex(1024, 700, (ctx, w, h) => {
    ctx.fillStyle = '#e8ddcc'; ctx.fillRect(0, 0, w, h);
    const img = ctx.getImageData(0, 0, w, h);
    for (let i = 0; i < img.data.length; i += 4) {
      const v = (Math.random() - 0.5) * 14;
      img.data[i] += v; img.data[i + 1] += v; img.data[i + 2] += v;
    }
    ctx.putImageData(img, 0, 0);
    ctx.strokeStyle = 'rgba(150,118,84,.55)'; ctx.lineWidth = 10; ctx.strokeRect(34, 34, w - 68, h - 68);
    ctx.lineWidth = 3; ctx.strokeRect(62, 62, w - 124, h - 124);
    ctx.strokeStyle = 'rgba(150,118,84,.28)'; ctx.lineWidth = 2;
    for (let i = 0; i < 9; i++) {
      ctx.beginPath(); ctx.ellipse(w / 2, h / 2, 60 + i * 34, 40 + i * 24, 0, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.fillStyle = 'rgba(176,141,87,.35)';
    for (let x = 90; x < w - 80; x += 46) { ctx.beginPath(); ctx.arc(x, 48, 5, 0, 7); ctx.fill(); ctx.beginPath(); ctx.arc(x, h - 48, 5, 0, 7); ctx.fill(); }
  });
}

function radialTex(inner = 'rgba(0,0,0,0.55)', outer = 'rgba(0,0,0,0)', ring = false) {
  return canvasTex(256, 256, (ctx, w) => {
    const g = ctx.createRadialGradient(w / 2, w / 2, ring ? w * 0.28 : 0, w / 2, w / 2, w / 2);
    if (ring) { g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.35, inner); g.addColorStop(1, outer); }
    else { g.addColorStop(0, inner); g.addColorStop(1, outer); }
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, w);
  }, false);
}

/* ------------------------------------------------------------------ */
/* Materials                                                           */
/* ------------------------------------------------------------------ */
function makeMaterials(maxAniso) {
  const wood = woodTexture(); wood.anisotropy = maxAniso;
  const weave = weaveTexture(); weave.repeat.set(10, 10);
  const jali = jaliTexture(); jali.repeat.set(2.2, 1.4);
  const M = {};
  M.wood = new THREE.MeshPhysicalMaterial({ map: wood, roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.32 });
  M.woodDark = new THREE.MeshPhysicalMaterial({ map: wood, color: 0x9a8676, roughness: 0.5, clearcoat: 0.2 });
  M.woodLight = new THREE.MeshPhysicalMaterial({ map: wood, color: 0xffe4cc, roughness: 0.4, clearcoat: 0.4, clearcoatRoughness: 0.3 });
  M.jali = new THREE.MeshPhysicalMaterial({ map: wood, alphaMap: jali, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.45, clearcoat: 0.3 });
  const fabric = (color) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.92, sheen: 0.7, sheenRoughness: 0.75, sheenColor: new THREE.Color(0xfff2dd), bumpMap: weave, bumpScale: 0.6,
  });
  M.cream = fabric(0xd9c7aa);
  M.ivory = fabric(0xebe3d6);
  M.mustard = fabric(0xb07f1f);
  M.terracotta = fabric(0x96472f);
  M.taupe = fabric(0xb39d80);
  M.brass = new THREE.MeshStandardMaterial({ color: 0xc9a46a, metalness: 1, roughness: 0.28 });
  // Mirror: a painted soft "reflection" reads better than a real env reflection at this scale
  const refl = canvasTex(256, 512, (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#f4ece0'); g.addColorStop(0.55, '#d9cbb6'); g.addColorStop(1, '#a8927a');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(255,255,255,.35)';
    ctx.beginPath(); ctx.moveTo(w * 0.15, 0); ctx.lineTo(w * 0.42, 0); ctx.lineTo(w * 0.05, h); ctx.lineTo(-w * 0.2, h); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,.18)';
    ctx.beginPath(); ctx.moveTo(w * 0.55, 0); ctx.lineTo(w * 0.65, 0); ctx.lineTo(w * 0.3, h); ctx.lineTo(w * 0.2, h); ctx.fill();
  });
  M.mirror = new THREE.MeshStandardMaterial({ map: refl, metalness: 0.6, roughness: 0.08, envMapIntensity: 0.6 });
  M.ceramic = new THREE.MeshPhysicalMaterial({ color: 0xf2ede4, roughness: 0.25, clearcoat: 0.8 });
  return M;
}

/* ------------------------------------------------------------------ */
/* Geometry helpers                                                    */
/* ------------------------------------------------------------------ */
const rbox = (w, h, d, mat, r = 0.012, seg = 3) => {
  const rr = Math.min(r, Math.min(w, h, d) / 2 - 0.0005);
  return new THREE.Mesh(new RoundedBoxGeometry(w, h, d, seg, Math.max(0.0005, rr)), mat);
};
const at = (mesh, x, y, z, rx = 0, ry = 0, rz = 0) => { mesh.position.set(x, y, z); mesh.rotation.set(rx, ry, rz); return mesh; };
const leg = (h, mat, rTop = 0.032, rBot = 0.022) => new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBot, h, 18), mat);

function archShape(w, h, ox = 0, oy = 0, path = false) {
  const s = path ? new THREE.Path() : new THREE.Shape();
  const hw = w / 2, r = hw;
  s.moveTo(ox - hw, oy);
  s.lineTo(ox + hw, oy);
  s.lineTo(ox + hw, oy + h - r);
  s.absarc(ox, oy + h - r, r, 0, Math.PI, false);
  s.lineTo(ox - hw, oy);
  return s;
}

/* ------------------------------------------------------------------ */
/* Furniture models (base at y = 0, centred on x/z, front faces +z)    */
/* ------------------------------------------------------------------ */
function buildSofa(M) {
  const g = new THREE.Group();
  const W = 2.24, D = 0.92;
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => g.add(at(leg(0.14, M.woodDark, 0.034, 0.024), sx * (W / 2 - 0.08), 0.07, sz * (D / 2 - 0.07))));
  g.add(at(rbox(W - 0.1, 0.16, D, M.wood, 0.02), 0, 0.22, 0));
  // seat + back cushions
  [-0.69, 0, 0.69].forEach((x) => {
    g.add(at(rbox(0.68, 0.17, 0.74, M.cream, 0.07, 5), x, 0.385, 0.07));
    g.add(at(rbox(0.68, 0.48, 0.19, M.cream, 0.08, 5), x, 0.66, -0.29, -0.13));
  });
  g.add(at(rbox(W - 0.14, 0.52, 0.06, M.wood, 0.015), 0, 0.5, -0.43));
  // wooden arms with carved jali panel
  [-1, 1].forEach((sx) => {
    const x = sx * (W / 2 - 0.04);
    g.add(at(rbox(0.08, 0.52, 0.08, M.wood, 0.012), x, 0.42, D / 2 - 0.04));
    g.add(at(rbox(0.08, 0.52, 0.08, M.wood, 0.012), x, 0.42, -D / 2 + 0.04));
    g.add(at(rbox(0.13, 0.055, D + 0.04, M.woodLight, 0.02), x, 0.69, 0));
    g.add(at(rbox(0.07, 0.06, D - 0.1, M.wood, 0.01), x, 0.33, 0));
    const p = new THREE.Mesh(new THREE.PlaneGeometry(D - 0.16, 0.3), M.jali);
    g.add(at(p, x, 0.51, 0, 0, Math.PI / 2, 0));
  });
  // throw pillows
  g.add(at(rbox(0.43, 0.43, 0.14, M.mustard, 0.065, 5), -0.74, 0.69, -0.12, -0.22, 0.05, 0.1));
  g.add(at(rbox(0.43, 0.43, 0.14, M.terracotta, 0.065, 5), 0.74, 0.69, -0.12, -0.22, -0.05, -0.1));
  g.add(at(rbox(0.38, 0.38, 0.13, M.taupe, 0.06, 5), 0.42, 0.66, -0.06, -0.3, -0.2, -0.05));
  return g;
}

function buildBed(M) {
  const g = new THREE.Group();
  const W = 1.74, L = 2.14;
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => g.add(at(leg(0.1, M.woodDark, 0.04, 0.032), sx * (W / 2 - 0.07), 0.05, sz * (L / 2 - 0.07))));
  g.add(at(rbox(W, 0.26, L, M.wood, 0.025), 0, 0.23, 0));
  g.add(at(rbox(1.62, 0.22, 2.02, M.ivory, 0.08, 5), 0, 0.47, 0));
  g.add(at(rbox(1.7, 0.2, 1.44, M.ivory, 0.07, 5), 0, 0.53, 0.32));
  g.add(at(rbox(1.716, 0.212, 0.44, M.terracotta, 0.07, 5), 0, 0.53, 0.66));
  // pillows & cushions
  [-0.37, 0.37].forEach((x) => g.add(at(rbox(0.64, 0.15, 0.38, M.ivory, 0.07, 5), x, 0.74, -0.8, -1.12)));
  g.add(at(rbox(0.42, 0.13, 0.32, M.mustard, 0.06, 5), -0.22, 0.73, -0.6, -1.0, 0, 0.06));
  g.add(at(rbox(0.42, 0.13, 0.32, M.taupe, 0.06, 5), 0.22, 0.73, -0.6, -1.0, 0, -0.06));
  // arched wooden headboard with upholstered inset
  const hw = 0.93, sideH = 1.06, topH = 1.32;
  const s = new THREE.Shape();
  s.moveTo(-hw, 0); s.lineTo(hw, 0); s.lineTo(hw, sideH);
  s.bezierCurveTo(hw * 0.55, sideH, hw * 0.4, topH, 0, topH);
  s.bezierCurveTo(-hw * 0.4, topH, -hw * 0.55, sideH, -hw, sideH);
  s.lineTo(-hw, 0);
  const hb = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 0.07, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.012, bevelSegments: 3, curveSegments: 40 }), M.wood);
  g.add(at(hb, 0, 0, -L / 2 - 0.08));
  const iw = 0.76, ib = 0.62, ih = 0.96, it = 1.17;
  const s2 = new THREE.Shape();
  s2.moveTo(-iw, ib); s2.lineTo(iw, ib); s2.lineTo(iw, ih);
  s2.bezierCurveTo(iw * 0.55, ih, iw * 0.4, it, 0, it);
  s2.bezierCurveTo(-iw * 0.4, it, -iw * 0.55, ih, -iw, ih);
  s2.lineTo(-iw, ib);
  const pad = new THREE.Mesh(new THREE.ExtrudeGeometry(s2, { depth: 0.04, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.025, bevelSegments: 5, curveSegments: 40 }), M.taupe);
  g.add(at(pad, 0, 0, -L / 2 + 0.01));
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.035, 24, 16), M.brass);
  g.add(at(knob, 0, topH + 0.02, -L / 2 - 0.045));
  return g;
}

function buildWardrobe(M) {
  const g = new THREE.Group();
  const W = 1.26, H = 2.0, D = 0.6, base = 0.08;
  g.add(at(rbox(W - 0.04, base, D - 0.04, M.woodDark, 0.006), 0, base / 2, 0));
  g.add(at(rbox(W, H, D, M.woodDark, 0.012), 0, base + H / 2, 0));
  g.add(at(rbox(W + 0.06, 0.06, D + 0.06, M.wood, 0.015), 0, base + H + 0.03, 0));
  // louvred doors
  const doorW = W / 2 - 0.015, doorH = H - 0.06, z = D / 2 + 0.016;
  const slat = new THREE.BoxGeometry(doorW - 0.11, 0.012, 0.05);
  const count = Math.floor((doorH - 0.16) / 0.052);
  const slats = new THREE.InstancedMesh(slat, M.wood, count * 2);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.62, 0, 0)), one = new THREE.Vector3(1, 1, 1);
  let k = 0;
  [-1, 1].forEach((sx) => {
    const cx = sx * (doorW / 2 + 0.006);
    const cy = base + H / 2;
    g.add(at(rbox(0.055, doorH, 0.035, M.wood, 0.006), cx - doorW / 2 + 0.0275, cy, z));
    g.add(at(rbox(0.055, doorH, 0.035, M.wood, 0.006), cx + doorW / 2 - 0.0275, cy, z));
    g.add(at(rbox(doorW - 0.1, 0.07, 0.035, M.wood, 0.006), cx, cy + doorH / 2 - 0.035, z));
    g.add(at(rbox(doorW - 0.1, 0.07, 0.035, M.wood, 0.006), cx, cy - doorH / 2 + 0.035, z));
    g.add(at(rbox(doorW - 0.1, 0.06, 0.035, M.wood, 0.006), cx, cy, z));
    for (let i = 0; i < count; i++) {
      const y = cy - doorH / 2 + 0.1 + i * 0.052;
      if (Math.abs(y - cy) < 0.045) continue;
      m4.compose(new THREE.Vector3(cx, y, z - 0.004), q, one);
      slats.setMatrixAt(k++, m4);
    }
    const hdl = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.26, 16), M.brass);
    g.add(at(hdl, sx * 0.04, cy + 0.02, z + 0.045));
  });
  slats.count = k;
  g.add(slats);
  return g;
}

function buildDresser(M) {
  const g = new THREE.Group();
  const W = 1.1, D = 0.46;
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => g.add(at(leg(0.56, M.wood, 0.03, 0.02), sx * (W / 2 - 0.06), 0.28, sz * (D / 2 - 0.05))));
  g.add(at(rbox(W - 0.06, 0.17, D - 0.04, M.wood, 0.01), 0, 0.645, 0));
  g.add(at(rbox(W, 0.036, D, M.woodLight, 0.012), 0, 0.748, 0));
  [-0.345, 0, 0.345].forEach((x) => {
    g.add(at(rbox(0.32, 0.13, 0.02, M.woodLight, 0.006), x, 0.645, D / 2 - 0.01));
    g.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.015, 16, 12), M.brass), x, 0.645, D / 2 + 0.012));
  });
  // arched mirror
  const fw = 0.68, fh = 0.94;
  const outer = archShape(fw, fh);
  outer.holes.push(archShape(fw - 0.09, fh - 0.09, 0, 0.045, true));
  const frame = new THREE.Mesh(new THREE.ExtrudeGeometry(outer, { depth: 0.035, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.008, bevelSegments: 2, curveSegments: 40 }), M.wood);
  const glassGeo = new THREE.ShapeGeometry(archShape(fw - 0.08, fh - 0.08, 0, 0.04), 40);
  const gp = glassGeo.attributes.position, guv = glassGeo.attributes.uv;
  for (let i = 0; i < gp.count; i++) guv.setXY(i, (gp.getX(i) + fw / 2) / fw, gp.getY(i) / fh);
  const glass = new THREE.Mesh(glassGeo, M.mirror);
  const mirror = new THREE.Group();
  mirror.add(frame); mirror.add(at(glass, 0, 0, 0.018));
  g.add(at(mirror, 0, 0.8, -D / 2 + 0.06, -0.07));
  g.add(at(rbox(0.5, 0.04, 0.1, M.wood, 0.01), 0, 0.786, -D / 2 + 0.07));
  // vase
  const pts = [[0, 0], [0.05, 0], [0.065, 0.04], [0.07, 0.1], [0.05, 0.17], [0.03, 0.2], [0.035, 0.23], [0, 0.23]].map(([x, y]) => new THREE.Vector2(x, y));
  g.add(at(new THREE.Mesh(new THREE.LatheGeometry(pts, 40), M.ceramic), 0.4, 0.766, -0.05));
  g.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.07, 0.025, 32), M.brass), -0.38, 0.779, 0.02));
  // stool
  const st = new THREE.Group();
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => st.add(at(leg(0.36, M.wood, 0.02, 0.015), sx * 0.13, 0.18, sz * 0.13)));
  st.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.04, 40), M.wood), 0, 0.37, 0));
  const cushion = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.205, 0.09, 40), M.mustard);
  st.add(at(cushion, 0, 0.435, 0));
  g.add(at(st, 0.05, 0, 0.55));
  return g;
}

/* ------------------------------------------------------------------ */
/* Scene                                                               */
/* ------------------------------------------------------------------ */
// Drop order follows the brief: sofa, queen bed, wardrobe, dressing table.
const PIECES = [
  { build: buildSofa, pos: [-1.05, 0, 0.95], rotY: 0.32, size: [2.4, 1.1], label: 'Sofa', labelAt: [-0.75, 1.0, 0.1] },
  { build: buildBed, pos: [0.95, 0, -1.25], rotY: -0.38, size: [2.0, 2.5], label: 'Queen Bed', labelAt: [0, 1.55, -1.1] },
  { build: buildWardrobe, pos: [-2.25, 0, -1.55], rotY: 0.42, size: [1.4, 0.8], label: 'Wardrobe', labelAt: [0, 2.35, 0] },
  { build: buildDresser, pos: [2.35, 0, 0.75], rotY: -0.7, size: [1.3, 1.3], label: 'Dressing Table', labelAt: [0, 1.95, -0.2] },
];
export const THRESHOLDS = [0.05, 0.24, 0.43, 0.62];

export function createFurnitureScene(canvas, opts = {}) {
  const { reducedMotion = false, onLand = () => {}, onLeave = () => {}, labelsEl = null } = opts;
  const small = window.matchMedia('(max-width: 900px)').matches;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!opts.preserve });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 1.6 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.45;

  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 100);

  scene.add(new THREE.HemisphereLight(0xfff3e2, 0x8a6a4c, 0.55));
  const sun = new THREE.DirectionalLight(0xffdcb0, 2.2);
  sun.position.set(4.5, 9, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
  Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 30 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.025;
  sun.shadow.radius = 4;
  scene.add(sun);
  const fill = new THREE.PointLight(0xffc98a, 6, 14, 1.6);
  fill.position.set(-4, 3.2, 3);
  scene.add(fill);

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.2 }));
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  const rugTex = rugTexture();
  rugTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  const rug = new THREE.Mesh(new RoundedBoxGeometry(6.0, 0.02, 4.1, 2, 0.008), new THREE.MeshStandardMaterial({ map: rugTex, roughness: 1 }));
  rug.position.set(0, 0.01, -0.25);
  rug.receiveShadow = true;
  scene.add(rug);

  const M = makeMaterials(renderer.capabilities.getMaxAnisotropy());
  const blobTex = radialTex('rgba(40,26,14,0.6)', 'rgba(40,26,14,0)');
  const dustTex = radialTex('rgba(255,248,236,0.9)', 'rgba(255,248,236,0)', true);

  const state = PIECES.map((cfg, i) => {
    const obj = cfg.build(M);
    const meshes = [];
    obj.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; meshes.push(o); } });
    const holder = new THREE.Group();
    holder.position.set(cfg.pos[0], 0, cfg.pos[2]);
    holder.add(obj);
    holder.visible = false;
    scene.add(holder);

    const blob = new THREE.Mesh(new THREE.PlaneGeometry(cfg.size[0] * 1.35, cfg.size[1] * 1.35), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, opacity: 0 }));
    blob.rotation.set(-Math.PI / 2, 0, cfg.rotY);
    blob.position.set(cfg.pos[0], 0.025, cfg.pos[2]);
    scene.add(blob);

    const dust = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: dustTex, transparent: true, depthWrite: false, opacity: 0 }));
    dust.rotation.x = -Math.PI / 2;
    dust.position.set(cfg.pos[0], 0.03, cfg.pos[2]);
    scene.add(dust);

    const box = new THREE.Box3().setFromObject(obj);
    const sign = i % 2 ? -1 : 1;
    return {
      cfg, holder, obj, blob, dust, meshes, height: box.max.y, casting: true,
      mode: 'hidden', y: 0, vy: 0, startY: 6.5,
      tilt0: { x: 0.55 * sign, z: -0.45 * sign, y: 1.1 * sign },
      wx: 0, wz: 0, wvx: 0, wvz: 0, q: 0, qv: 0, dustT: -1, landed: false,
      label: null,
    };
  });

  if (labelsEl) {
    state.forEach((s, i) => {
      const el = document.createElement('span');
      el.className = 'pieces__tag';
      el.innerHTML = `<i>0${i + 1}</i>${s.cfg.label}`;
      labelsEl.appendChild(el);
      s.label = el;
    });
  }

  const G = -30;
  function drop(s, i) {
    s.mode = 'dropping'; s.holder.visible = true;
    s.landed = false; s.dustT = -1;
    if (reducedMotion) { s.y = 0; s.vy = 0; s.mode = 'landed'; s.landed = true; onLand(i); return; }
    if (s.y <= 0.001) s.y = s.startY;
    s.vy = Math.min(s.vy, 0);
  }
  function leave(s, i) {
    s.mode = 'leaving';
    s.vy = Math.max(s.vy, 2);
    if (s.landed) onLeave(i);
    s.landed = false;
    if (reducedMotion) { s.mode = 'hidden'; s.holder.visible = false; s.y = 0; }
  }

  function step(s, i, dt) {
    if (s.mode === 'dropping') {
      s.vy += G * dt;
      s.y += s.vy * dt;
      if (s.y <= 0) {
        s.y = 0;
        const speed = -s.vy;
        if (speed > 1.6) {
          s.vy = speed * 0.26;
          s.qv += speed * 0.055;
          const k = Math.min(1, speed / 20);
          s.wvx += -s.tilt0.x * 0.35 * k * 6;
          s.wvz += -s.tilt0.z * 0.35 * k * 6;
          if (!s.landed) { s.landed = true; s.dustT = 0; onLand(i); }
        } else { s.vy = 0; s.mode = 'landed'; }
      }
    } else if (s.mode === 'leaving') {
      s.vy += 34 * dt;
      s.y += s.vy * dt;
      if (s.y > s.startY) { s.mode = 'hidden'; s.holder.visible = false; s.y = 0; s.vy = 0; }
    }
    // springs: squash and wobble
    s.qv += (-420 * s.q - 16 * s.qv) * dt; s.q += s.qv * dt;
    s.q = Math.max(-0.08, Math.min(0.16, s.q));
    s.wvx += (-140 * s.wx - 9 * s.wvx) * dt; s.wx += s.wvx * dt;
    s.wvz += (-140 * s.wz - 9 * s.wvz) * dt; s.wz += s.wvz * dt;

    const air = s.mode === 'hidden' ? 1 : Math.min(1, s.y / s.startY);
    const airK = s.landed && s.mode !== 'leaving' ? 0 : Math.pow(air, 0.8);
    s.holder.position.y = s.y;
    s.holder.rotation.set(s.tilt0.x * airK + s.wx, s.cfg.rotY + s.tilt0.y * airK, s.tilt0.z * airK + s.wz);
    s.holder.scale.set(1 + s.q * 0.5, 1 - s.q, 1 + s.q * 0.5);
    // Only cast real shadows near the floor; the soft blob handles the approach.
    const cast = s.y < 1.8;
    if (cast !== s.casting) { s.casting = cast; s.meshes.forEach((m) => { m.castShadow = cast; }); }

    const vis = s.holder.visible ? 1 - Math.min(1, s.y / 6) : 0;
    s.blob.material.opacity = 0.55 * vis * vis;
    const bs = 0.55 + 0.45 * vis;
    s.blob.scale.set(bs, bs, 1);

    if (s.dustT >= 0) {
      s.dustT += dt;
      const t = s.dustT / 0.9;
      if (t >= 1) { s.dustT = -1; s.dust.material.opacity = 0; }
      else {
        const sc = Math.max(s.cfg.size[0], s.cfg.size[1]) * (0.8 + 1.1 * (1 - Math.pow(1 - t, 3)));
        s.dust.scale.set(sc, sc, 1);
        s.dust.material.opacity = 0.55 * (1 - t);
      }
    }
  }

  // camera framing
  let progress = 0, camP = 0, mouseX = 0, mx = 0;
  const target = new THREE.Vector3(0, 0.55, -0.35);
  function frame() {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    const aspect = w / h;
    camera.aspect = aspect;
    const dist = 11.6 * Math.max(1, 1.2 / aspect);
    const ang = -0.12 + (camP - 0.5) * 0.32 + mx * 0.06;
    camera.position.set(Math.sin(ang) * dist, 4.6 + dist * 0.12, Math.cos(ang) * dist);
    camera.lookAt(target);
    camera.updateProjectionMatrix();
  }
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    frame();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

  if (!small) {
    window.addEventListener('pointermove', (e) => { mouseX = (e.clientX / window.innerWidth) * 2 - 1; }, { passive: true });
  }

  const v3 = new THREE.Vector3();
  function placeLabels() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    state.forEach((s) => {
      if (!s.label) return;
      const show = s.landed && s.mode !== 'leaving' && s.y < 0.05;
      s.label.classList.toggle('is-on', show);
      v3.set(s.cfg.labelAt[0], s.cfg.labelAt[1], s.cfg.labelAt[2]);
      s.holder.localToWorld(v3).project(camera);
      s.label.style.transform = `translate(${((v3.x + 1) / 2 * w).toFixed(1)}px, ${((1 - v3.y) / 2 * h).toFixed(1)}px) translate(-50%, -100%)`;
    });
  }

  let running = false, last = 0, raf = 0, disposed = false;
  function loop(now) {
    if (!running || disposed) return;
    const dt = Math.min(0.1, (now - last) / 1000 || 0.016);
    last = now;
    const k = reducedMotion ? 1 : 1 - Math.pow(0.04, dt);
    camP += (progress - camP) * k;
    mx += (mouseX - mx) * (1 - Math.pow(0.08, dt));
    // fixed sub-steps keep the springs stable and the fall real-time even at low frame rates
    for (let rem = dt; rem > 1e-6; rem -= 1 / 120) { const h = Math.min(rem, 1 / 120); state.forEach((s, i) => step(s, i, h)); }
    frame();
    renderer.render(scene, camera);
    placeLabels();
    raf = requestAnimationFrame(loop);
  }

  return {
    setProgress(p) {
      progress = p;
      state.forEach((s, i) => {
        const want = p >= THRESHOLDS[i];
        if (want && (s.mode === 'hidden' || s.mode === 'leaving')) drop(s, i);
        else if (!want && (s.mode === 'dropping' || s.mode === 'landed')) leave(s, i);
      });
    },
    start() { if (running) return; running = true; last = performance.now(); raf = requestAnimationFrame(loop); },
    stop() { running = false; cancelAnimationFrame(raf); },
    // Render the final, fully-landed composition once (used for static fallbacks)
    renderFinal() {
      state.forEach((s) => { s.holder.visible = true; s.y = 0; s.mode = 'landed'; s.landed = true; step(s, 0, 0); });
      camP = progress = 0.5; frame(); renderer.render(scene, camera); placeLabels();
    },
    dispose() { disposed = true; running = false; ro.disconnect(); renderer.dispose(); },
  };
}
