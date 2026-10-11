// HOUSEMAX signature living room, modelled procedurally in Three.js.
//
// Units are metres. The room is an open-front architectural cutaway: the front (+Z) side has no wall
// so a camera can travel in from outside. Every major element is its own named Object3D whose origin
// sits at its floor contact point, so it can be moved, floated or re-finished on its own.
//
// ROOM_ROOT
//   ARCHITECTURE  FLOOR · WALLS · CEILING · WINDOWS · DOORS · WALL_PANELS · STAIRCASE
//   FURNITURE     SOFA · LOUNGE_CHAIR · COFFEE_TABLE · SIDE_TABLE · TV_CONSOLE · DINING_TABLE · DINING_CHAIRS
//   LIGHTING      CEILING_LIGHTS · FLOOR_LAMP · ACCENT_LIGHTS
//   DECORATION    PLANTS · BOOKS · VASES · DECORATIVE_OBJECTS · CURTAINS · RUG
//   AI_ELEMENTS   BLUEPRINT · AI_HIGHLIGHT
//   MATERIAL_ELEMENTS  floating finish cards
//   UI_ELEMENTS   interface panels (no baked text; the page overlays HTML labels)
//   MATERIAL_VARIANTS  (data only: userData.variants)
//   INTERACTION_POINTS empties used to place HTML labels
//   CAMERA_TARGETS     CAM_<name> / CAM_<name>_TARGET empties
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import * as tex from "./textures.js";

export const ROOM = { minX: -5.5, maxX: 5.5, back: -4.5, front: 3.0, height: 3.1 };

// Finishes the user can switch between. Values are real material properties.
export const VARIANTS = {
  wood: {
    label: "Wood",
    options: {
      oak: { label: "Light oak", color: "#d9bc93", roughness: 0.55 },
      walnut: { label: "Dark walnut", color: "#6a4630", roughness: 0.45 },
      ash: { label: "Smoked ash", color: "#9c8a78", roughness: 0.6 },
    },
  },
  stone: {
    label: "Floor stone",
    options: {
      marble: { label: "White marble", color: "#f3efe9", roughness: 0.12 },
      travertine: { label: "Warm travertine", color: "#d6bfa0", roughness: 0.42 },
      graphite: { label: "Graphite stone", color: "#7d7a76", roughness: 0.3 },
    },
  },
  fabric: {
    label: "Upholstery",
    options: {
      linen: { label: "Natural linen", color: "#ddd4c6" },
      charcoal: { label: "Charcoal wool", color: "#4b4947" },
      sage: { label: "Sage bouclé", color: "#9aa68f" },
      terracotta: { label: "Terracotta velvet", color: "#b5654a" },
    },
  },
  walls: {
    label: "Walls",
    options: {
      ivory: { label: "Warm ivory", color: "#efe7dc" },
      greige: { label: "Greige", color: "#d6cdc1" },
      clay: { label: "Soft clay", color: "#d9b9a3" },
    },
  },
  light: {
    label: "Lighting",
    options: {
      warm: { label: "Warm 2700K", color: "#ffd2a1", intensity: 1.0 },
      neutral: { label: "Neutral 3500K", color: "#ffe8cf", intensity: 1.0 },
      cool: { label: "Cool 4500K", color: "#e3ecff", intensity: 1.05 },
    },
  },
};

// ---------- small modelling helpers ----------
const box = (w, h, d, mat, { r = 0, seg = 2 } = {}) => {
  const g = r > 0 ? new RoundedBoxGeometry(w, h, d, seg, r) : new THREE.BoxGeometry(w, h, d);
  const m = new THREE.Mesh(g, mat);
  m.castShadow = m.receiveShadow = true;
  return m;
};
const cyl = (rt, rb, h, mat, seg = 32) => {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat);
  m.castShadow = m.receiveShadow = true;
  return m;
};
const at = (obj, x, y, z) => { obj.position.set(x, y, z); return obj; };
const group = (name, ...children) => {
  const g = new THREE.Group();
  g.name = name;
  children.forEach((c) => c && g.add(c));
  return g;
};
const named = (obj, name) => { obj.name = name; return obj; };

function uvScale(geometry, sx, sy) {
  const uv = geometry.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * sx, uv.getY(i) * sy);
  uv.needsUpdate = true;
  return geometry;
}

// Object-space box mapping: texel density follows real size, so a 6 cm chair arm and a 2.6 m console
// show grain at the same scale instead of stretching one texture over every face.
function boxUV(geometry, metres, grainAxis = "y") {
  if (geometry.userData.boxUV) return;
  const pos = geometry.attributes.position, nor = geometry.attributes.normal, uv = geometry.attributes.uv;
  if (!pos || !nor || !uv) return;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const ax = Math.abs(nor.getX(i)), ay = Math.abs(nor.getY(i)), az = Math.abs(nor.getZ(i));
    let u, v;
    if (ay >= ax && ay >= az) { u = x; v = z; } // tops: grain runs along the long (x) axis
    else if (ax >= az) { u = z; v = y; }
    else { u = x; v = y; }
    if (grainAxis === "x" && !(ay >= ax && ay >= az)) [u, v] = [v, u];
    uv.setXY(i, u / metres, v / metres);
  }
  uv.needsUpdate = true;
  geometry.userData.boxUV = true;
}

// ---------- materials ----------
export function createMaterials() {
  const marble = tex.marble({ size: 1024, repeat: [1, 1] });
  const planks = tex.woodPlanks({ size: 1024 });
  const grain = tex.woodGrain({ size: 512 });
  const weave = tex.fabric({ size: 512, weave: 96 });
  const plaster = tex.plaster({ size: 512, repeat: [3, 2] });
  const concrete = tex.concrete({ size: 512, repeat: [3, 3] });

  const std = (o) => new THREE.MeshStandardMaterial(o);
  const m = {
    stoneFloor: std({ ...marble, color: VARIANTS.stone.options.marble.color, roughness: 0.12, metalness: 0, envMapIntensity: 0.9 }),
    concrete: std({ ...concrete, color: "#b9b4ad", roughness: 0.9 }),
    woodFloor: std({ ...tex.woodPlanks({ size: 1024, planks: 8, seed: 41 }), color: "#cfae84", roughness: 0.5 }),
    wall: std({ ...plaster, color: VARIANTS.walls.options.ivory.color, roughness: 0.92 }),
    ceiling: std({ color: "#f6f2ec", roughness: 0.95 }),
    woodPanel: std({ ...planks, color: VARIANTS.wood.options.oak.color, roughness: 0.55 }),
    wood: std({ ...grain, color: VARIANTS.wood.options.oak.color, roughness: 0.5 }),
    fabric: std({ ...weave, color: VARIANTS.fabric.options.linen.color, roughness: 0.95, normalScale: new THREE.Vector2(0.35, 0.35) }),
    fabricAccent: std({ ...weave, color: "#b9a68d", roughness: 0.95 }),
    leather: std({ color: "#8a5a3c", roughness: 0.48 }),
    blackMetal: std({ color: "#1f1d1b", roughness: 0.35, metalness: 0.85 }),
    brass: std({ color: "#c49a5a", roughness: 0.28, metalness: 1 }),
    glass: new THREE.MeshPhysicalMaterial({ color: "#dfe9ee", roughness: 0.05, metalness: 0, transparent: true, opacity: 0.18, depthWrite: false }),
    tvScreen: std({ color: "#0d0e10", roughness: 0.15, metalness: 0.3, emissive: "#121820", emissiveIntensity: 0.4 }),
    sheer: std({ color: "#f4efe7", roughness: 1, transparent: true, opacity: 0.72, side: THREE.DoubleSide }),
    rug: std({ ...tex.fabric({ size: 256, weave: 64, seed: 13, repeat: [6, 4] }), color: "#cbbca8", roughness: 1 }),
    ceramic: std({ color: "#ece6dc", roughness: 0.35 }),
    ceramicDark: std({ color: "#3d3833", roughness: 0.4 }),
    leaf: std({ color: "#4f6b45", roughness: 0.7, side: THREE.DoubleSide, userData: { noOutline: true } }),
    leafLight: std({ color: "#6f8a5c", roughness: 0.7, side: THREE.DoubleSide, userData: { noOutline: true } }),
    soil: std({ color: "#3b2f27", roughness: 1 }),
    stoneTop: std({ ...tex.marble({ size: 512, seed: 19 }), color: "#ebe5dc", roughness: 0.18 }),
    lampShade: std({ color: "#fff4e3", roughness: 0.9, emissive: "#ffd9a8", emissiveIntensity: 0.0, side: THREE.DoubleSide }),
    downlight: new THREE.MeshBasicMaterial({ color: "#fff3df" }),
    cove: new THREE.MeshBasicMaterial({ color: "#ffe2ba", transparent: true, opacity: 0.0 }),
    books: ["#7d5a44", "#c9b79c", "#3e4a52", "#a3473a", "#e5ddd0"].map((c) => std({ color: c, roughness: 0.8 })),
  };
  return m;
}

// ---------- architecture ----------
function buildArchitecture(M) {
  const { minX, maxX, back, front, height: H } = ROOM;
  const W = maxX - minX, D = front - back;
  const cx = (minX + maxX) / 2, cz = (back + front) / 2;

  // FLOOR: raw slab (always) + stone finish that can be revealed over it
  const slab = named(box(W + 0.6, 0.3, D + 0.6, M.concrete), "FLOOR_SLAB");
  at(slab, cx, -0.15, cz + 0.3);
  const finishGeo = uvScale(new THREE.PlaneGeometry(W, D), W / 2.4, D / 2.4);
  const finish = named(new THREE.Mesh(finishGeo, M.stoneFloor), "FLOOR_FINISH");
  finish.rotation.x = -Math.PI / 2;
  finish.position.set(cx, 0.002, cz);
  finish.receiveShadow = true;
  const floor = group("FLOOR", slab, finish);

  // WALLS (left wall is mostly glass: piers + header around the window opening)
  const t = 0.2;
  const backWall = named(box(W, H, t, M.wall), "WALL_BACK");
  at(backWall, cx, H / 2, back - t / 2);
  const rightWall = named(box(t, H, D, M.wall), "WALL_RIGHT");
  at(rightWall, maxX + t / 2, H / 2, cz);
  const winZ0 = -3.9, winZ1 = 1.9;
  const leftBackPier = named(box(t, H, winZ0 - back, M.wall), "WALL_LEFT_PIER_BACK");
  at(leftBackPier, minX - t / 2, H / 2, (back + winZ0) / 2);
  const leftFrontPier = named(box(t, H, front - winZ1, M.wall), "WALL_LEFT_PIER_FRONT");
  at(leftFrontPier, minX - t / 2, H / 2, (winZ1 + front) / 2);
  const header = named(box(t, 0.18, winZ1 - winZ0, M.wall), "WALL_LEFT_HEADER");
  at(header, minX - t / 2, H - 0.09, (winZ0 + winZ1) / 2);
  const skirting = named(box(W, 0.08, 0.02, M.wall), "SKIRTING_BACK");
  at(skirting, cx, 0.04, back + 0.01);
  const walls = group("WALLS", backWall, rightWall, leftBackPier, leftFrontPier, header, skirting);

  // CEILING with a lowered perimeter (false ceiling) and an opening above the stair
  // Slab split in two so the stair rises through a real opening (x 2.3 → wall, first 1.15 m from the back)
  const stairOpening = { x0: 2.3, x1: maxX, z0: back, z1: back + 1.15 };
  const ceilA = named(box(stairOpening.x0 - minX, 0.12, D, M.ceiling), "CEILING_SLAB");
  at(ceilA, (minX + stairOpening.x0) / 2, H + 0.06, cz);
  const ceilB = named(box(maxX - stairOpening.x0, 0.12, front - stairOpening.z1, M.ceiling), "CEILING_SLAB_STAIR_SIDE");
  at(ceilB, (stairOpening.x0 + maxX) / 2, H + 0.06, (stairOpening.z1 + front) / 2);
  const ceilMain = group("CEILING_SLABS", ceilA, ceilB);
  ceilA.castShadow = ceilB.castShadow = false;
  // Represent the opening by covering only the non-stair part with the drop panel.
  const drop = named(box(6.2, 0.14, 4.4, M.ceiling), "FALSE_CEILING");
  at(drop, -1.6, H - 0.17, -1.6);
  drop.castShadow = false;
  const coveGeo = new THREE.PlaneGeometry(6.0, 4.2);
  const cove = named(new THREE.Mesh(coveGeo, M.cove), "COVE_GLOW");
  cove.rotation.x = Math.PI / 2;
  at(cove, -1.6, H - 0.245, -1.6);
  const ceiling = group("CEILING", ceilMain, drop, cove);
  ceiling.userData.stairOpening = stairOpening;

  // WINDOWS: black steel frames with mullions + glass, floor to ceiling on the left wall
  const windows = group("WINDOWS");
  const glass = named(new THREE.Mesh(new THREE.PlaneGeometry(winZ1 - winZ0, H - 0.2), M.glass), "WINDOW_GLASS");
  glass.rotation.y = Math.PI / 2;
  at(glass, minX - 0.05, (H - 0.2) / 2 + 0.02, (winZ0 + winZ1) / 2);
  windows.add(glass);
  const frames = group("WINDOW_FRAMES");
  const nMull = 5;
  for (let i = 0; i <= nMull; i++) {
    const z = winZ0 + ((winZ1 - winZ0) * i) / nMull;
    frames.add(at(named(box(0.06, H - 0.18, 0.05, M.blackMetal), `MULLION_${i}`), minX - 0.05, (H - 0.18) / 2, z));
  }
  frames.add(at(named(box(0.07, 0.06, winZ1 - winZ0, M.blackMetal), "TRANSOM_TOP"), minX - 0.05, H - 0.2, (winZ0 + winZ1) / 2));
  frames.add(at(named(box(0.07, 0.05, winZ1 - winZ0, M.blackMetal), "TRANSOM_LOW"), minX - 0.05, 0.03, (winZ0 + winZ1) / 2));
  frames.add(at(named(box(0.05, 0.035, winZ1 - winZ0, M.blackMetal), "TRANSOM_MID"), minX - 0.05, 2.35, (winZ0 + winZ1) / 2));
  windows.add(frames);
  windows.userData.span = [winZ0, winZ1];

  // DOORS: tall pivot door on the right wall near the front
  const doorFrame = named(box(0.08, 2.5, 1.18, M.blackMetal), "DOOR_FRAME");
  at(doorFrame, maxX - 0.03, 1.25, 1.6);
  const doorLeaf = named(box(0.05, 2.42, 1.06, M.woodPanel), "DOOR_LEAF");
  at(doorLeaf, maxX - 0.08, 1.23, 1.6);
  const handle = named(box(0.03, 0.6, 0.03, M.brass), "DOOR_HANDLE");
  at(handle, maxX - 0.13, 1.1, 1.18);
  const doors = group("DOORS", doorFrame, doorLeaf, handle);

  // WALL_PANELS: vertical fluted oak cladding on the feature wall behind the TV
  const panels = group("WALL_PANELS");
  const panelX0 = -4.6, panelX1 = 1.6, slatW = 0.12, gap = 0.035;
  const backer = named(box(panelX1 - panelX0 + 0.1, H - 0.02, 0.03, M.woodPanel), "PANEL_BACKER");
  at(backer, (panelX0 + panelX1) / 2, (H - 0.02) / 2, back + 0.016);
  panels.add(backer);
  const slatGeo = new RoundedBoxGeometry(slatW, H - 0.04, 0.045, 2, 0.012);
  for (let x = panelX0 + slatW / 2; x < panelX1; x += slatW + gap) {
    const s = new THREE.Mesh(slatGeo, M.woodPanel);
    s.castShadow = s.receiveShadow = true;
    at(s, x, (H - 0.04) / 2, back + 0.055);
    panels.add(s);
  }
  panels.userData.label = "Fluted oak feature wall";

  // STAIRCASE: floating oak treads on a steel stringer, glass balustrade, rising to the upper floor
  const stair = group("STAIRCASE");
  const steps = 12, rise = H / steps, run = 0.27;
  const sx0 = 2.4;
  for (let i = 0; i < steps; i++) {
    const tread = named(box(run + 0.02, 0.06, 1.0, M.wood, { r: 0.01 }), `TREAD_${i}`);
    at(tread, sx0 + i * run + run / 2, rise * (i + 1) - 0.03, back + 0.55);
    stair.add(tread);
  }
  const stringerLen = Math.hypot(steps * run, H);
  const stringer = named(box(stringerLen, 0.08, 0.06, M.blackMetal), "STRINGER");
  stringer.rotation.z = Math.atan2(H, steps * run);
  at(stringer, sx0 + (steps * run) / 2, H / 2 - 0.08, back + 0.06);
  stair.add(stringer);
  const rail = new THREE.Mesh(new THREE.PlaneGeometry(stringerLen, 0.95), M.glass);
  rail.rotation.z = Math.atan2(H, steps * run);
  at(rail, sx0 + (steps * run) / 2 - 0.25, H / 2 + 0.45, back + 1.07);
  named(rail, "BALUSTRADE_GLASS");
  stair.add(rail);

  return group("ARCHITECTURE", floor, walls, ceiling, windows, doors, panels, stair);
}

// ---------- furniture ----------
function buildSofa(M) {
  // L-shaped: main run along X facing the TV (-Z), return on the left facing +X. Origin: front-left foot.
  const seatH = 0.42, depth = 0.98, mainLen = 3.3, retLen = 1.7;
  const sofa = group("SOFA");
  const base = (len, d) => box(len, 0.16, d, M.blackMetal, { r: 0.02 });
  const mainBase = at(base(mainLen, depth), mainLen / 2, 0.1, 0);
  const plinth = named(group("SOFA_MAIN"), "SOFA_MAIN");
  plinth.add(mainBase);
  plinth.add(at(box(mainLen, 0.22, depth - 0.08, M.fabric, { r: 0.06, seg: 3 }), mainLen / 2, 0.29, 0.02));
  // seat cushions
  const nSeat = 3;
  for (let i = 0; i < nSeat; i++) {
    const w = (mainLen - 0.06) / nSeat;
    plinth.add(at(named(box(w - 0.02, 0.15, depth - 0.25, M.fabric, { r: 0.06, seg: 3 }), `SEAT_CUSHION_${i}`), 0.03 + w / 2 + i * w, seatH + 0.02, -0.09));
    plinth.add(at(named(box(w - 0.04, 0.42, 0.2, M.fabric, { r: 0.08, seg: 3 }), `BACK_CUSHION_${i}`), 0.03 + w / 2 + i * w, seatH + 0.28, depth / 2 - 0.16));
  }
  plinth.add(at(named(box(mainLen, 0.5, 0.14, M.fabric, { r: 0.05, seg: 3 }), "SOFA_BACK"), mainLen / 2, 0.55, depth / 2 - 0.05));
  plinth.add(at(named(box(0.18, 0.32, depth, M.fabric, { r: 0.06, seg: 3 }), "SOFA_ARM_RIGHT"), mainLen - 0.06, 0.5, 0));
  plinth.position.set(0, 0, 0);
  sofa.add(plinth);

  const ret = group("SOFA_RETURN");
  ret.add(at(base(depth, retLen), 0, 0.1, 0));
  ret.add(at(box(depth - 0.08, 0.22, retLen, M.fabric, { r: 0.06, seg: 3 }), 0.02, 0.29, 0));
  ret.add(at(named(box(depth - 0.25, 0.15, retLen - 0.06, M.fabric, { r: 0.06, seg: 3 }), "CHAISE_CUSHION"), 0.09, seatH + 0.02, 0));
  ret.add(at(box(0.14, 0.5, retLen, M.fabric, { r: 0.05, seg: 3 }), -depth / 2 + 0.05, 0.55, 0));
  ret.add(at(box(depth, 0.32, 0.18, M.fabric, { r: 0.06, seg: 3 }), 0, 0.5, -retLen / 2 + 0.06));
  ret.position.set(depth / 2 - 0.0, 0, -retLen / 2 - depth / 2 + 0.0);
  sofa.add(ret);

  // scatter cushions
  const pillow = (c, x, z, ry) => {
    const p = box(0.46, 0.42, 0.14, c, { r: 0.07, seg: 4 });
    p.rotation.set(-0.2, ry, 0);
    return at(p, x, seatH + 0.32, z);
  };
  sofa.add(named(group("SCATTER_CUSHIONS", pillow(M.fabricAccent, 0.45, 0.22, 0.15), pillow(M.leather, 1.0, 0.24, -0.08), pillow(M.fabricAccent, 2.85, 0.24, -0.2)), "SCATTER_CUSHIONS"));
  return sofa;
}

function buildLoungeChair(M) {
  const c = group("LOUNGE_CHAIR");
  const shell = box(0.82, 0.16, 0.82, M.leather, { r: 0.07, seg: 4 });
  shell.rotation.x = -0.12;
  c.add(at(shell, 0, 0.36, 0));
  const back = box(0.82, 0.62, 0.14, M.leather, { r: 0.07, seg: 4 });
  back.rotation.x = -0.32;
  c.add(at(back, 0, 0.68, 0.36));
  c.add(at(box(0.08, 0.3, 0.66, M.wood, { r: 0.03 }), -0.42, 0.5, 0.05));
  c.add(at(box(0.08, 0.3, 0.66, M.wood, { r: 0.03 }), 0.42, 0.5, 0.05));
  [[-0.32, -0.3], [0.32, -0.3], [-0.32, 0.32], [0.32, 0.32]].forEach(([x, z]) => {
    const leg = cyl(0.018, 0.014, 0.32, M.wood, 12);
    c.add(at(leg, x, 0.16, z));
  });
  return c;
}

function buildCoffeeTable(M) {
  const t = group("COFFEE_TABLE");
  const top = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.05, 64), M.stoneTop);
  top.castShadow = top.receiveShadow = true;
  top.scale.set(1.35, 1, 0.85);
  t.add(at(top, 0, 0.38, 0));
  const plinth = cyl(0.42, 0.46, 0.34, M.wood, 48);
  plinth.scale.set(1.3, 1, 0.8);
  t.add(at(plinth, 0, 0.18, 0));
  // books + bowl on top
  const stack = group("TABLE_BOOKS");
  [0, 1, 2].forEach((i) => stack.add(at(box(0.32 - i * 0.03, 0.035, 0.24 - i * 0.02, M.books[i]), 0, 0.42 + i * 0.036, 0)));
  stack.position.set(-0.35, 0, 0.05);
  stack.rotation.y = 0.3;
  t.add(stack);
  const bowl = new THREE.Mesh(new THREE.SphereGeometry(0.13, 32, 16, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), M.ceramicDark);
  bowl.castShadow = true;
  t.add(at(bowl, 0.35, 0.53, -0.05));
  bowl.rotation.x = Math.PI;
  return t;
}

function buildSideTable(M, name) {
  const t = group(name);
  t.add(at(cyl(0.24, 0.24, 0.03, M.brass, 40), 0, 0.55, 0));
  t.add(at(cyl(0.02, 0.02, 0.52, M.brass, 12), 0, 0.28, 0));
  t.add(at(cyl(0.18, 0.2, 0.02, M.brass, 40), 0, 0.01, 0));
  const vase = cyl(0.05, 0.08, 0.26, M.ceramic, 24);
  t.add(at(vase, 0.05, 0.7, 0));
  return t;
}

function buildTVUnit(M) {
  const tv = group("TV_CONSOLE");
  const consoleBody = named(box(2.6, 0.42, 0.45, M.wood, { r: 0.015 }), "CONSOLE_BODY");
  tv.add(at(consoleBody, 0, 0.36, 0));
  for (let i = 0; i < 3; i++) tv.add(at(box(0.84, 0.36, 0.01, M.woodPanel), -0.86 + i * 0.86, 0.36, 0.228));
  tv.add(at(box(2.5, 0.12, 0.38, M.blackMetal), 0, 0.075, -0.02));
  const screen = group("TELEVISION");
  screen.add(at(box(1.95, 1.12, 0.04, M.blackMetal, { r: 0.008 }), 0, 0, 0));
  const glassFace = new THREE.Mesh(new THREE.PlaneGeometry(1.91, 1.08), M.tvScreen);
  screen.add(at(glassFace, 0, 0, 0.021));
  screen.position.set(0, 1.55, -0.12);
  tv.add(screen);
  // decor on console
  tv.add(at(cyl(0.06, 0.09, 0.32, M.ceramic, 24), 0.95, 0.73, 0));
  tv.add(at(cyl(0.05, 0.05, 0.2, M.ceramicDark, 24), 1.1, 0.67, 0.05));
  const books = group("CONSOLE_BOOKS");
  M.books.forEach((b, i) => books.add(at(box(0.04, 0.24 + (i % 3) * 0.03, 0.18, b), i * 0.045, 0.69 + (i % 3) * 0.015, 0)));
  books.position.x = -1.15;
  tv.add(books);
  return tv;
}

function buildDining(M) {
  const table = group("DINING_TABLE");
  const top = box(2.2, 0.05, 1.0, M.wood, { r: 0.012 });
  table.add(at(top, 0, 0.74, 0));
  [[-0.85, 0], [0.85, 0]].forEach(([x]) => {
    const leg = box(0.08, 0.7, 0.8, M.blackMetal);
    table.add(at(leg, x, 0.36, 0));
  });
  table.add(at(cyl(0.07, 0.1, 0.18, M.ceramic, 24), -0.3, 0.86, 0));
  table.add(at(cyl(0.05, 0.08, 0.28, M.ceramicDark, 24), 0.05, 0.91, 0.08));

  const chairs = group("DINING_CHAIRS");
  const chair = (i) => {
    const c = group(`DINING_CHAIR_${i}`);
    c.add(at(box(0.46, 0.06, 0.46, M.fabric, { r: 0.025 }), 0, 0.47, 0));
    const backrest = box(0.46, 0.4, 0.05, M.wood, { r: 0.02 });
    backrest.rotation.x = 0.08;
    c.add(at(backrest, 0, 0.72, 0.22));
    [[-0.2, -0.2], [0.2, -0.2], [-0.2, 0.2], [0.2, 0.2]].forEach(([x, z]) => c.add(at(cyl(0.016, 0.014, 0.45, M.wood, 10), x, 0.225, z)));
    return c;
  };
  const seats = [[-0.6, -0.78, 0], [0.6, -0.78, 0], [-0.6, 0.78, Math.PI], [0.6, 0.78, Math.PI], [-1.42, 0, Math.PI / 2], [1.42, 0, -Math.PI / 2]];
  seats.forEach(([x, z, r], i) => {
    const c = chair(i);
    c.position.set(x, 0, z);
    c.rotation.y = r + Math.PI;
    chairs.add(c);
  });
  return { table, chairs };
}

// ---------- lighting fixtures ----------
function buildLighting(M) {
  const H = ROOM.height;
  const ceilingLights = group("CEILING_LIGHTS");
  const discGeo = new THREE.CircleGeometry(0.055, 24);
  const spots = [];
  for (let ix = 0; ix < 4; ix++) for (let iz = 0; iz < 3; iz++) spots.push([-4.1 + ix * 1.65, -3.2 + iz * 1.5]);
  spots.forEach(([x, z], i) => {
    const d = new THREE.Mesh(discGeo, M.downlight);
    d.rotation.x = Math.PI / 2;
    d.name = `DOWNLIGHT_${i}`;
    ceilingLights.add(at(d, x, H - 0.242, z));
  });
  // pendants over the dining table
  const pendants = group("DINING_PENDANTS");
  [-0.55, 0.55].forEach((dx, i) => {
    const p = group(`PENDANT_${i}`);
    p.add(at(cyl(0.004, 0.004, 1.1, M.blackMetal, 6), 0, -0.55, 0));
    const shade = new THREE.Mesh(new THREE.SphereGeometry(0.17, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), M.brass);
    shade.material = M.brass;
    p.add(at(shade, 0, -1.2, 0));
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 8), M.lampShade);
    p.add(at(bulb, 0, -1.17, 0));
    p.position.set(3.4 + dx, H, -1.3);
    pendants.add(p);
  });
  ceilingLights.add(pendants);

  const lamp = group("FLOOR_LAMP");
  lamp.add(at(cyl(0.16, 0.18, 0.04, M.blackMetal, 32), 0, 0.02, 0));
  const arc = new THREE.Mesh(
    new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(new THREE.Vector3(0, 0.04, 0), new THREE.Vector3(0.1, 2.5, 0), new THREE.Vector3(1.25, 1.95, 0)), 40, 0.014, 8),
    M.brass,
  );
  arc.castShadow = true;
  lamp.add(arc);
  const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.26, 0.26, 40, 1, true), M.lampShade);
  shade.castShadow = true;
  lamp.add(at(named(shade, "LAMP_SHADE"), 1.25, 1.83, 0));

  const accent = group("ACCENT_LIGHTS");
  const strip = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.01, 0.02), M.cove);
  accent.add(at(named(strip, "CONSOLE_LED"), 0, 0.005, 0.24));
  return { ceilingLights, lamp, accent };
}

// ---------- decoration ----------
function buildPlant(M, name, scale = 1) {
  const p = group(name);
  p.add(at(cyl(0.22, 0.17, 0.5, M.ceramic, 32), 0, 0.25, 0));
  p.add(at(cyl(0.2, 0.2, 0.02, M.soil, 24), 0, 0.49, 0));
  const leafGeo = new THREE.SphereGeometry(1, 12, 8);
  leafGeo.scale(0.07, 0.28, 0.015);
  const rnd = mulberry(name.length * 31);
  for (let i = 0; i < 26; i++) {
    const l = new THREE.Mesh(leafGeo, i % 3 ? M.leaf : M.leafLight);
    const a = rnd() * Math.PI * 2, h = 0.75 + rnd() * 1.1, r = 0.08 + rnd() * 0.3;
    l.position.set(Math.cos(a) * r, h, Math.sin(a) * r);
    l.rotation.set((rnd() - 0.5) * 1.6, a, (rnd() - 0.5) * 1.2 + (r > 0.25 ? 0.6 : 0));
    l.castShadow = true;
    p.add(l);
  }
  p.add(at(cyl(0.012, 0.016, 1.2, M.wood, 6), 0, 1.0, 0));
  p.scale.setScalar(scale);
  return p;
}

function mulberry(a) {
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function buildDecoration(M) {
  const plants = group("PLANTS", at(buildPlant(M, "PLANT_WINDOW", 1.1), -4.85, 0, -3.65), at(buildPlant(M, "PLANT_STAIR", 0.8), 2.05, 0, -3.9), at(buildPlant(M, "PLANT_ENTRY", 0.9), 4.9, 0, 0.6));
  const books = group("BOOKS");
  const vases = group("VASES");
  const tall = cyl(0.09, 0.13, 0.62, M.ceramicDark, 32);
  vases.add(at(named(tall, "VASE_FLOOR"), 1.75, 0.31, -4.1));
  const deco = group("DECORATIVE_OBJECTS");
  const sculpture = new THREE.Mesh(new THREE.TorusKnotGeometry(0.08, 0.025, 96, 12, 2, 3), M.brass);
  sculpture.castShadow = true;
  deco.add(at(named(sculpture, "SCULPTURE"), -2.4, 0.86, -4.18));
  // art panel above the dining sideboard area (abstract, no imagery)
  const art = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.4), new THREE.MeshStandardMaterial({ color: "#c8a888", roughness: 0.9 }));
  deco.add(at(named(art, "ART_PANEL"), maxXWall() - 0.02, 1.65, -1.3));
  art.rotation.y = -Math.PI / 2;

  const curtains = group("CURTAINS");
  const [z0, z1] = [-3.9, 1.9];
  const pleatGeo = new THREE.PlaneGeometry(1, ROOM.height - 0.22, 24, 1);
  const pos = pleatGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) pos.setZ(i, Math.sin(pos.getX(i) * Math.PI * 12) * 0.035);
  pleatGeo.computeVertexNormals();
  [[z0 + 0.45, 0.9], [z1 - 0.45, 0.9]].forEach(([z, w], i) => {
    const c = new THREE.Mesh(pleatGeo, M.sheer);
    c.scale.x = w;
    c.rotation.y = Math.PI / 2;
    c.castShadow = false;
    curtains.add(at(named(c, `CURTAIN_${i}`), ROOM.minX + 0.18, (ROOM.height - 0.22) / 2 + 0.02, z));
  });
  curtains.add(at(box(0.03, 0.03, z1 - z0, M.blackMetal), ROOM.minX + 0.18, ROOM.height - 0.22, (z0 + z1) / 2));

  const rugGeo = new THREE.PlaneGeometry(3.6, 2.6);
  const rug = new THREE.Mesh(rugGeo, M.rug);
  rug.rotation.x = -Math.PI / 2;
  rug.receiveShadow = true;
  const rugGroup = group("RUG", at(rug, 0, 0.008, 0));
  rugGroup.position.set(-1.5, 0, -1.25);
  return group("DECORATION", plants, books, vases, deco, curtains, rugGroup);
}
const maxXWall = () => ROOM.maxX;

// ---------- AI / UI layers ----------
function buildBlueprint(root) {
  // Edge outlines of architecture and furniture: the "plan" state of the room.
  const mat = new THREE.LineBasicMaterial({ color: "#7fa7c9", transparent: true, opacity: 0, depthWrite: false });
  const blue = group("BLUEPRINT");
  const grid = new THREE.GridHelper(14, 56, "#7fa7c9", "#7fa7c9");
  grid.material.transparent = true;
  grid.material.opacity = 0;
  grid.material.depthWrite = false;
  grid.position.set(0, 0.012, -0.75);
  grid.name = "BLUEPRINT_GRID";
  blue.add(grid);
  const outlines = group("BLUEPRINT_OUTLINES");
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    if (!o.isMesh || o.material?.transparent || o.material?.userData?.noOutline) return;
    if (o.geometry.attributes.position.count > 1500) return;
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 25), mat);
    edges.matrixAutoUpdate = false;
    edges.matrix.copy(o.matrixWorld);
    edges.userData.source = o;
    outlines.add(edges);
  });
  blue.add(outlines);
  blue.userData.material = mat;
  return blue;
}

function buildAIHighlight(target) {
  const bb = new THREE.Box3().setFromObject(target);
  const size = bb.getSize(new THREE.Vector3()).addScalar(0.12);
  const center = bb.getCenter(new THREE.Vector3());
  const mat = new THREE.LineBasicMaterial({ color: "#e66f4f", transparent: true, opacity: 0, depthWrite: false });
  const lines = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(size.x, size.y, size.z)), mat);
  lines.position.copy(center);
  lines.name = "AI_HIGHLIGHT_BOX";
  // corner markers
  const dotMat = new THREE.MeshBasicMaterial({ color: "#e66f4f", transparent: true, opacity: 0 });
  const dots = group("AI_HIGHLIGHT_CORNERS");
  [-1, 1].forEach((sx) => [-1, 1].forEach((sz) => {
    const d = new THREE.Mesh(new THREE.SphereGeometry(0.03, 12, 8), dotMat);
    dots.add(at(d, center.x + (sx * size.x) / 2, center.y + size.y / 2, center.z + (sz * size.z) / 2));
  }));
  const g = group("AI_HIGHLIGHT", lines, dots);
  g.userData.materials = [mat, dotMat];
  return g;
}

function buildUIPanels() {
  const panels = group("UI_ELEMENTS");
  const specs = [
    { name: "UI_PANEL_LAYOUT", pos: [-3.6, 1.9, 0.6], rot: 0.35, w: 1.0, h: 0.62, rows: 3 },
    { name: "UI_PANEL_STYLE", pos: [0.9, 1.75, 0.9], rot: -0.3, w: 0.9, h: 0.56, rows: 2, swatches: ["#d9bc93", "#6a4630", "#ddd4c6", "#4b4947"] },
    { name: "UI_PANEL_LIGHT", pos: [3.6, 2.15, 0.2], rot: -0.45, w: 0.8, h: 0.5, rows: 2 },
  ];
  specs.forEach((s) => {
    const mat = new THREE.MeshBasicMaterial({ map: tex.uiPanel({ rows: s.rows, swatches: s.swatches || [] }), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(s.w, s.h), mat);
    m.name = s.name;
    m.position.set(...s.pos);
    m.rotation.y = s.rot;
    m.userData.base = m.position.clone();
    panels.add(m);
  });
  return panels;
}

function buildMaterialCards() {
  const cards = group("MATERIAL_ELEMENTS");
  const colors = [VARIANTS.wood.options.oak.color, VARIANTS.wood.options.walnut.color, VARIANTS.stone.options.marble.color, VARIANTS.stone.options.travertine.color, VARIANTS.fabric.options.linen.color, VARIANTS.fabric.options.charcoal.color];
  colors.forEach((c, i) => {
    const mat = new THREE.MeshStandardMaterial({ color: c, roughness: 0.5, transparent: true, opacity: 0 });
    const card = new THREE.Mesh(new RoundedBoxGeometry(0.22, 0.3, 0.012, 2, 0.02), mat);
    const a = -0.9 + i * 0.36;
    card.position.set(-1.0 + Math.sin(a) * 1.9, 1.35 + Math.cos(i * 1.3) * 0.12, 0.6 + Math.cos(a) * 0.35);
    card.rotation.y = -a * 0.6;
    card.name = `MATERIAL_CARD_${i}`;
    card.userData.base = card.position.clone();
    cards.add(card);
  });
  return cards;
}

function empties(spec, groupName) {
  const g = group(groupName);
  Object.entries(spec).forEach(([name, p]) => {
    const e = new THREE.Object3D();
    e.name = name;
    e.position.set(...p);
    g.add(e);
  });
  return g;
}

// ---------- public API ----------
export function createRoom() {
  const M = createMaterials();
  const root = group("ROOM_ROOT");

  const architecture = buildArchitecture(M);
  const sofa = buildSofa(M);
  sofa.position.set(-3.2, 0, 0.15);
  const lounge = buildLoungeChair(M);
  lounge.position.set(0.95, 0, -1.55);
  lounge.rotation.y = Math.PI / 2 - 0.45;
  const coffee = buildCoffeeTable(M);
  coffee.position.set(-1.45, 0, -1.25);
  const side = group("SIDE_TABLE", at(buildSideTable(M, "SIDE_TABLE_RIGHT"), 0.45, 0, 0.3));
  const tv = buildTVUnit(M);
  tv.position.set(-1.45, 0, ROOM.back + 0.33);
  const { table: dining, chairs } = buildDining(M);
  dining.position.set(3.4, 0, -1.3);
  chairs.position.set(3.4, 0, -1.3);
  const furniture = group("FURNITURE", sofa, lounge, coffee, side, tv, dining, chairs);

  const { ceilingLights, lamp, accent } = buildLighting(M);
  lamp.position.set(-4.55, 0, 0.75);
  lamp.rotation.y = -Math.PI / 2 + 0.75;
  accent.position.copy(tv.position);
  const lighting = group("LIGHTING", ceilingLights, lamp, accent);

  const decoration = buildDecoration(M);
  root.add(architecture, furniture, lighting, decoration);

  const blueprint = buildBlueprint(root);
  const highlight = buildAIHighlight(sofa);
  const aiElements = group("AI_ELEMENTS", blueprint, highlight);
  const ui = buildUIPanels();
  const cards = buildMaterialCards();

  const variants = group("MATERIAL_VARIANTS");
  variants.userData.variants = VARIANTS;
  variants.visible = false;

  const points = empties({
    POINT_SOFA: [-1.5, 1.15, 0.6], POINT_COFFEE_TABLE: [-1.45, 0.75, -1.25], POINT_LOUNGE_CHAIR: [0.95, 1.2, -1.55],
    POINT_FLOOR: [-0.5, 0.05, -2.5], POINT_FEATURE_WALL: [-3.6, 2.4, ROOM.back + 0.1], POINT_DINING: [3.4, 1.15, -1.3],
    POINT_LAMP: [-3.3, 2.0, 0.6], POINT_WINDOW: [ROOM.minX + 0.1, 1.8, -1.0], POINT_STAIR: [4.2, 2.0, ROOM.back + 0.6],
  }, "INTERACTION_POINTS");

  const cams = empties({
    CAM_OUTSIDE: [0.6, 1.9, 11.5], CAM_OUTSIDE_TARGET: [0, 1.3, -1.5],
    CAM_ENTRY: [0.2, 1.65, 5.4], CAM_ENTRY_TARGET: [-0.8, 1.2, -2.0],
    CAM_LIVING: [3.3, 1.75, 3.9], CAM_LIVING_TARGET: [-1.6, 0.95, -1.9],
    CAM_DETAIL: [-0.1, 1.05, 0.6], CAM_DETAIL_TARGET: [-2.2, 0.55, -0.6],
    CAM_DINING: [0.6, 1.6, 1.8], CAM_DINING_TARGET: [3.6, 0.9, -1.6],
    CAM_WINDOW: [2.8, 1.5, 1.6], CAM_WINDOW_TARGET: [-5.0, 1.4, -1.2],
    CAM_OVERVIEW: [5.5, 4.6, 9.0], CAM_OVERVIEW_TARGET: [-0.6, 0.9, -1.6],
  }, "CAMERA_TARGETS");

  root.add(aiElements, cards, ui, variants, points, cams);

  // world-scale UVs for timber, upholstery and stone surfaces (planks/panels keep their own layout)
  const density = new Map([[M.wood, 0.9], [M.fabric, 0.5], [M.fabricAccent, 0.5], [M.stoneTop, 1.4], [M.leather, 0.6], [M.woodPanel, 2.4]]);
  root.traverse((o) => {
    if (o.isMesh && density.has(o.material)) boxUV(o.geometry, density.get(o.material));
  });

  // selectable items for the explorer, with human labels and the finishes that apply to them
  const info = {
    SOFA: { title: "Modular L-shaped sofa", text: "Low-slung sectional with a deep chaise, feather-wrapped cushions and a matt steel plinth.", finishes: ["fabric"], category: "Sofas" },
    LOUNGE_CHAIR: { title: "Leather lounge chair", text: "Saddle-leather shell on solid timber arms, angled for reading by the window.", finishes: ["wood"], category: "Chairs" },
    COFFEE_TABLE: { title: "Marble coffee table", text: "Elliptical marble top on a turned timber plinth.", finishes: ["wood"], category: "Coffee Tables" },
    TV_CONSOLE: { title: "Media console & TV", text: "Floating timber console with fluted fronts and a wall-mounted 85\" screen.", finishes: ["wood"], category: "Storage" },
    DINING_TABLE: { title: "Six-seat dining table", text: "Solid timber top on blackened steel legs, lit by twin brass pendants.", finishes: ["wood"], category: "Dining" },
    DINING_CHAIRS: { title: "Dining chairs", text: "Upholstered seats with curved timber backs.", finishes: ["fabric", "wood"], category: "Dining" },
    FLOOR_LAMP: { title: "Arc floor lamp", text: "Brushed brass arc with a linen shade, reaching over the sofa.", finishes: ["light"], category: "Lighting" },
    FLOOR: { title: "Stone flooring", text: "Large-format honed stone laid across the living and dining zones.", finishes: ["stone"], category: "Flooring" },
    WALL_PANELS: { title: "Fluted feature wall", text: "Vertical timber slats with shadow gaps, wrapping the media wall.", finishes: ["wood"], category: "Wall finishes" },
    WALLS: { title: "Plaster walls", text: "Hand-trowelled mineral plaster.", finishes: ["walls"], category: "Wall finishes" },
    STAIRCASE: { title: "Floating staircase", text: "Cantilevered timber treads on a single steel stringer with a frameless glass balustrade.", finishes: ["wood"], category: "Architecture" },
  };
  const byName = {};
  root.traverse((o) => { if (o.name) byName[o.name] = o; });
  Object.entries(info).forEach(([name, data]) => { if (byName[name]) { byName[name].userData.selectable = true; byName[name].userData.info = data; } });

  // which materials each finish category drives
  const finishTargets = {
    wood: [M.wood, M.woodPanel],
    stone: [M.stoneFloor],
    fabric: [M.fabric],
    walls: [M.wall],
  };
  const current = { wood: "oak", stone: "marble", fabric: "linen", walls: "ivory", light: "warm" };

  return {
    root, materials: M, byName, parts: { architecture, furniture, lighting, decoration, sofa, lounge, coffee, side, tv, dining, chairs, lamp, ceilingLights, accent },
    blueprint, highlight, ui, cards, points, cams, finishTargets, current,
  };
}

// Blend a finish category between two option keys (t: 0..1) by lerping real material properties.
const _a = new THREE.Color(), _b = new THREE.Color();
export function blendFinish(room, category, fromKey, toKey, t) {
  const opts = VARIANTS[category].options;
  const from = opts[fromKey], to = opts[toKey];
  if (category === "light") return; // handled by the stage (light colours)
  room.finishTargets[category].forEach((mat) => {
    _a.set(from.color); _b.set(to.color);
    mat.color.copy(_a.lerp(_b, t));
    if (from.roughness != null && to.roughness != null) mat.roughness = from.roughness + (to.roughness - from.roughness) * t;
  });
}

export function setFinish(room, category, key, materialsOverride) {
  const opt = VARIANTS[category]?.options[key];
  if (!opt) return;
  if (!materialsOverride) room.current[category] = key;
  if (category === "light") return;
  (materialsOverride || room.finishTargets[category]).forEach((mat) => {
    mat.color.set(opt.color);
    if (opt.roughness != null) mat.roughness = opt.roughness;
  });
}

// Shared modelling kit for the other HOUSEMAX rooms (rooms.js).
export const kit = { box, cyl, at, group, named, boxUV, uvScale, buildPlant, buildLoungeChair, buildDining, buildCoffeeTable, buildSideTable, buildSofa, buildTVUnit, mulberry };
