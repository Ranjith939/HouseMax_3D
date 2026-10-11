// Procedural, tileable PBR textures for the HOUSEMAX scenes.
// Everything is generated on a <canvas> at runtime, so the 3D scenes download no image files.
// Colour maps are luminance-only "detail" maps; the material's .color supplies the tint, which is
// what lets finishes (oak/walnut, marble/travertine, linen/charcoal) change through real material
// properties instead of overlays.
import * as THREE from "three";

// ---------- seeded, periodic value noise ----------
function makeNoise(seed) {
  const perm = new Uint8Array(512);
  let s = seed >>> 0 || 1;
  const rand = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const p = Array.from({ length: 256 }, (_, i) => i);
  for (let i = 255; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [p[i], p[j]] = [p[j], p[i]]; }
  for (let i = 0; i < 512; i++) perm[i] = p[i & 255];
  const val = new Float32Array(256).map(() => rand());
  const fade = (t) => t * t * (3 - 2 * t);
  // period keeps the lattice wrapping so the texture tiles seamlessly
  function noise(x, y, period) {
    const xi = Math.floor(x), yi = Math.floor(y);
    const xf = x - xi, yf = y - yi;
    const x0 = ((xi % period) + period) % period, y0 = ((yi % period) + period) % period;
    const x1 = (x0 + 1) % period, y1 = (y0 + 1) % period;
    const h = (a, b) => val[perm[perm[a & 255] + (b & 255)]];
    const u = fade(xf), v = fade(yf);
    const a = h(x0, y0) + (h(x1, y0) - h(x0, y0)) * u;
    const b = h(x0, y1) + (h(x1, y1) - h(x0, y1)) * u;
    return a + (b - a) * v;
  }
  function fbm(x, y, period, octaves = 5) {
    let sum = 0, amp = 0.5, norm = 0, f = 1;
    for (let o = 0; o < octaves; o++) {
      sum += noise(x * f, y * f, period * f) * amp;
      norm += amp; amp *= 0.5; f *= 2;
    }
    return sum / norm;
  }
  return { noise, fbm, rand };
}

function canvasOf(size) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  return c;
}

function toTexture(canvas, { color = true, repeat = [1, 1] } = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat[0], repeat[1]);
  tex.anisotropy = 8;
  tex.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Render a field fn(u, v) -> {l: luminance 0..1, r: roughness 0..1, h: height 0..1}
function renderField(size, fn) {
  const cl = canvasOf(size), cr = canvasOf(size);
  const il = cl.getContext("2d").createImageData(size, size);
  const ir = cr.getContext("2d").createImageData(size, size);
  const height = new Float32Array(size * size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const { l, r, h } = fn(x / size, y / size, x, y);
      const i = (y * size + x) * 4;
      const L = Math.max(0, Math.min(255, l * 255));
      il.data[i] = il.data[i + 1] = il.data[i + 2] = L; il.data[i + 3] = 255;
      const R = Math.max(0, Math.min(255, r * 255));
      ir.data[i] = ir.data[i + 1] = ir.data[i + 2] = R; ir.data[i + 3] = 255;
      height[y * size + x] = h ?? l;
    }
  }
  cl.getContext("2d").putImageData(il, 0, 0);
  cr.getContext("2d").putImageData(ir, 0, 0);
  return { colorCanvas: cl, roughCanvas: cr, height };
}

// Tangent-space normal map from a wrapped height field.
function normalFromHeight(height, size, strength) {
  const c = canvasOf(size);
  const img = c.getContext("2d").createImageData(size, size);
  const at = (x, y) => height[((y + size) % size) * size + ((x + size) % size)];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = (at(x + 1, y) - at(x - 1, y)) * strength;
      const dy = (at(x, y + 1) - at(x, y - 1)) * strength;
      const len = Math.hypot(dx, dy, 1);
      const i = (y * size + x) * 4;
      img.data[i] = ((-dx / len) * 0.5 + 0.5) * 255;
      img.data[i + 1] = ((dy / len) * 0.5 + 0.5) * 255;
      img.data[i + 2] = ((1 / len) * 0.5 + 0.5) * 255;
      img.data[i + 3] = 255;
    }
  }
  c.getContext("2d").putImageData(img, 0, 0);
  return c;
}

function bundle(field, size, { normal = 0, repeat = [1, 1] } = {}) {
  const out = {
    map: toTexture(field.colorCanvas, { repeat }),
    roughnessMap: toTexture(field.roughCanvas, { color: false, repeat }),
  };
  if (normal) out.normalMap = toTexture(normalFromHeight(field.height, size, normal), { color: false, repeat });
  return out;
}

// ---------- texture recipes ----------
export function marble({ size = 1024, seed = 7, repeat = [1, 1] } = {}) {
  const { fbm } = makeNoise(seed);
  const P = 4;
  const field = renderField(size, (u, v) => {
    const warp = fbm(u * P, v * P, P, 6);
    const vein = Math.abs(Math.sin((u * 1 + v * 2 + warp * 1.1) * Math.PI * 2));
    const fine = Math.abs(Math.sin((u * 3 + v * 5 + fbm(u * 8 + 3, v * 8, 8, 4) * 0.9) * Math.PI * 2));
    const cloud = fbm(u * 2 + 10, v * 2, 2, 4);
    const veins = Math.pow(1 - vein, 10) * 0.32 + Math.pow(1 - vein, 40) * 0.25 + Math.pow(1 - fine, 60) * 0.12;
    const l = 0.93 - cloud * 0.08 - veins;
    return { l, r: 0.1 + veins * 0.25 + cloud * 0.05, h: l };
  });
  return bundle(field, size, { repeat });
}

export function woodPlanks({ size = 1024, seed = 3, planks = 4, repeat = [1, 1] } = {}) {
  // straight-grained boards: each plank gets its own tone and grain offset; dark seams between boards
  const { fbm, noise } = makeNoise(seed);
  const field = renderField(size, (u, v) => {
    const pu = u * planks, idx = Math.floor(pu), pf = pu - idx;
    const offset = noise(idx * 7.3, 1.7, 64) * 10;
    const tone = 0.92 + (noise(idx * 3.1, 9.2, 64) - 0.5) * 0.16;
    const wander = fbm(pf * 2 + idx, v * 1.5 + offset, 2, 4) * 0.3;
    const lines = Math.sin((pf * 26 + wander * 10 + offset) * Math.PI) * 0.5 + 0.5;
    const figure = fbm(pf * 5 + idx * 2.1, v * 1.2 + offset, 5, 3);
    let l = tone * (0.8 + lines * 0.07 - Math.pow(figure, 3) * 0.16 + fbm(pf * 60, v * 2, 60, 2) * 0.05);
    let h = 0.5 + lines * 0.15;
    const seam = Math.min(pf, 1 - pf) * size / planks;
    if (seam < 1.4) { l *= 0.6; h = 0.1; }
    const endJoint = (v * 2 + noise(idx, 4.4, 64)) % 1;
    if (endJoint < 0.003) { l *= 0.65; h = 0.15; }
    return { l, r: 0.45 + (1 - lines) * 0.12, h };
  });
  return bundle(field, size, { normal: 1.6, repeat });
}

export function woodGrain({ size = 512, seed = 11, repeat = [1, 1] } = {}) {
  // straight-grained timber: fine lines along v, gently wandering, with occasional darker figure
  const { fbm } = makeNoise(seed);
  const field = renderField(size, (u, v) => {
    const wander = fbm(u * 2, v * 1, 2, 4) * 0.35;
    const lines = Math.sin((u * 40 + wander * 5) * Math.PI) * 0.5 + 0.5;
    const figure = fbm(u * 6 + 4, v * 1.5, 6, 3);
    const l = 0.8 + lines * 0.08 - Math.pow(figure, 3) * 0.18 + fbm(u * 64, v * 2, 64, 2) * 0.06;
    return { l, r: 0.45 + (1 - lines) * 0.12, h: lines * 0.6 + figure * 0.4 };
  });
  return bundle(field, size, { normal: 1.0, repeat });
}

export function fabric({ size = 512, seed = 5, weave = 96, repeat = [1, 1] } = {}) {
  const { fbm } = makeNoise(seed);
  const field = renderField(size, (u, v) => {
    const wx = Math.sin(u * weave * Math.PI * 2), wy = Math.sin(v * weave * Math.PI * 2);
    const over = (Math.floor(u * weave) + Math.floor(v * weave)) % 2 ? wx : wy;
    const slub = fbm(u * 6, v * 24, 6, 4);
    const h = 0.5 + over * 0.3 + (slub - 0.5) * 0.4;
    return { l: 0.84 + over * 0.05 + (slub - 0.5) * 0.12, r: 0.92, h };
  });
  return bundle(field, size, { normal: 1.6, repeat });
}

export function plaster({ size = 512, seed = 9, repeat = [1, 1] } = {}) {
  const { fbm } = makeNoise(seed);
  const field = renderField(size, (u, v) => {
    const n = fbm(u * 6, v * 6, 6, 6);
    return { l: 0.94 + (n - 0.5) * 0.07, r: 0.85 + (n - 0.5) * 0.1, h: n };
  });
  return bundle(field, size, { normal: 0.8, repeat });
}

export function concrete({ size = 512, seed = 21, repeat = [1, 1] } = {}) {
  const { fbm, noise } = makeNoise(seed);
  const field = renderField(size, (u, v) => {
    const n = fbm(u * 5, v * 5, 5, 6);
    const pits = noise(u * 160, v * 160, 160) > 0.93 ? 0.35 : 0;
    return { l: 0.78 + (n - 0.5) * 0.25 - pits, r: 0.8 + (n - 0.5) * 0.15, h: n - pits };
  });
  return bundle(field, size, { normal: 1.5, repeat });
}

export function terrazzo({ size = 512, seed = 31, repeat = [1, 1] } = {}) {
  const { fbm, noise } = makeNoise(seed);
  const field = renderField(size, (u, v) => {
    const chip = noise(u * 40, v * 40, 40);
    const fleck = chip > 0.8 ? 0.55 : chip < 0.12 ? 1.1 : 1;
    return { l: (0.88 + (fbm(u * 4, v * 4, 4) - 0.5) * 0.06) * fleck, r: 0.3, h: chip };
  });
  return bundle(field, size, { repeat });
}

// Flat-shaded UI card used by the AI interface panels: a rounded outline with a few
// abstract bars and dots. No text is baked in; the website overlays real text in HTML.
export function uiPanel({ w = 512, h = 320, accent = "#e66f4f", rows = 3, swatches = [] } = {}) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const g = c.getContext("2d");
  const r = 28;
  g.fillStyle = "rgba(252,248,243,0.92)";
  g.strokeStyle = "rgba(255,255,255,0.9)";
  g.lineWidth = 3;
  g.beginPath(); g.roundRect(4, 4, w - 8, h - 8, r); g.fill(); g.stroke();
  g.fillStyle = accent; g.beginPath(); g.arc(44, 44, 12, 0, Math.PI * 2); g.fill();
  g.fillStyle = "rgba(46,38,32,0.22)";
  for (let i = 0; i < rows; i++) {
    g.beginPath(); g.roundRect(34, 88 + i * 46, (w - 68) * (0.9 - i * 0.18), 14, 7); g.fill();
  }
  swatches.forEach((col, i) => {
    g.fillStyle = col;
    g.beginPath(); g.roundRect(34 + i * 74, h - 96, 58, 58, 14); g.fill();
  });
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Small canvases for HTML swatch previews on the materials page (same recipes as the 3D scene).
export function swatchCanvas(pattern, size = 256, seed = 1) {
  const recipe = { marble, wood: woodGrain, planks: woodPlanks, fabric, plaster, concrete, terrazzo }[pattern];
  if (!recipe) return null;
  return recipe({ size, seed }).map.image;
}
