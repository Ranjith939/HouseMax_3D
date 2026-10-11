// Additional HOUSEMAX rooms built from the same modelling kit and materials as the signature living
// room. Used to render original gallery/project imagery (scripts/render_gallery.py) and available to
// any page that wants a different room. Each builder returns { root, cams, M }.
import * as THREE from "three";
import { createMaterials, kit, VARIANTS } from "./room.js";
import * as tex from "./textures.js";

const { box, cyl, at, group, named, boxUV, buildPlant, buildLoungeChair, buildDining, buildSideTable, mulberry } = kit;

// Open-front shell: back wall, side walls, floor, ceiling with downlights and an optional window wall.
function shell(M, { w = 7, d = 6, h = 2.9, windowSide = "left", floor = "stoneFloor", backMat = "wall" } = {}) {
  const x0 = -w / 2, x1 = w / 2, back = -d, front = 0;
  const t = 0.2;
  const root = group("ARCHITECTURE");
  const fl = new THREE.Mesh(kit.uvScale(new THREE.PlaneGeometry(w, d), w / 2.4, d / 2.4), M[floor]);
  fl.rotation.x = -Math.PI / 2;
  fl.receiveShadow = true;
  root.add(at(named(fl, "FLOOR"), 0, 0.002, back / 2));
  root.add(at(box(w + 0.6, 0.3, d + 0.4, M.concrete), 0, -0.15, back / 2 + 0.2));
  root.add(at(named(box(w, h, t, M[backMat]), "WALL_BACK"), 0, h / 2, back - t / 2));
  const side = (x, name) => at(named(box(t, h, d, M.wall), name), x, h / 2, back / 2);
  if (windowSide !== "left") root.add(side(x0 - t / 2, "WALL_LEFT"));
  if (windowSide !== "right") root.add(side(x1 + t / 2, "WALL_RIGHT"));
  const ceil = named(box(w + 0.4, 0.12, d, M.ceiling), "CEILING");
  ceil.castShadow = false;
  root.add(at(ceil, 0, h + 0.06, back / 2));
  // glazing on the window side
  if (windowSide) {
    const wx = windowSide === "left" ? x0 - 0.05 : x1 + 0.05;
    const glass = new THREE.Mesh(new THREE.PlaneGeometry(d - 0.6, h - 0.15), M.glass);
    glass.rotation.y = Math.PI / 2;
    root.add(at(glass, wx, (h - 0.15) / 2, back / 2));
    const n = Math.round(d / 1.2);
    for (let i = 0; i <= n; i++) root.add(at(box(0.06, h - 0.12, 0.05, M.blackMetal), wx, (h - 0.12) / 2, back + 0.3 + ((d - 0.6) * i) / n));
    root.add(at(box(0.07, 0.06, d - 0.6, M.blackMetal), wx, h - 0.15, back / 2));
    root.add(at(box(0.07, 0.05, d - 0.6, M.blackMetal), wx, 0.03, back / 2));
    // header and short piers
    const pier = (z0, z1) => at(box(t, h, z1 - z0, M.wall), wx + (windowSide === "left" ? -0.08 : 0.08), h / 2, (z0 + z1) / 2);
    root.add(pier(back, back + 0.3), pier(front - 0.3, front));
  }
  // downlights
  const lights = group("CEILING_LIGHTS");
  const disc = new THREE.CircleGeometry(0.05, 20);
  for (let ix = 1; ix < Math.round(w / 1.6); ix++) for (let iz = 1; iz < Math.round(d / 1.6); iz++) {
    const m = new THREE.Mesh(disc, M.downlight);
    m.rotation.x = Math.PI / 2;
    lights.add(at(m, x0 + (w * ix) / Math.round(w / 1.6), h - 0.001, back + (d * iz) / Math.round(d / 1.6)));
  }
  root.add(lights);
  return { root, x0, x1, back, front, h };
}

function curtainSet(M, x, z0, z1, h) {
  const g = group("CURTAINS");
  const geo = new THREE.PlaneGeometry(1, h - 0.2, 24, 1);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) pos.setZ(i, Math.sin(pos.getX(i) * Math.PI * 12) * 0.035);
  geo.computeVertexNormals();
  [z0 + 0.4, z1 - 0.4].forEach((z) => {
    const c = new THREE.Mesh(geo, M.sheer);
    c.scale.x = 0.8;
    c.rotation.y = Math.PI / 2;
    g.add(at(c, x, (h - 0.2) / 2 + 0.02, z));
  });
  return g;
}

function pendant(M, x, y, z, drop = 0.9, r = 0.2, mat = "brass") {
  const p = group("PENDANT");
  p.add(at(cyl(0.004, 0.004, drop, M.blackMetal, 6), x, y - drop / 2, z));
  const shade = new THREE.Mesh(new THREE.SphereGeometry(r, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), M[mat]);
  shade.castShadow = true;
  p.add(at(shade, x, y - drop - 0.02, z));
  p.add(at(new THREE.Mesh(new THREE.SphereGeometry(r * 0.3, 16, 8), M.lampShade), x, y - drop + 0.01, z));
  return p;
}

function art(M, color, w, h) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ color, roughness: 0.9 }));
  const frame = box(w + 0.06, h + 0.06, 0.03, M.blackMetal);
  const g = group("ART");
  g.add(frame, at(m, 0, 0, 0.017));
  return g;
}

// ---------------- Bedroom ----------------
export function bedroom() {
  const M = createMaterials();
  const s = shell(M, { w: 6.4, d: 5.4, h: 2.9, windowSide: "left", floor: "woodFloor" });
  const root = group("ROOM_ROOT", s.root);
  // headboard wall: upholstered panels
  const head = group("HEADBOARD_WALL");
  for (let i = 0; i < 6; i++) head.add(at(box(0.5, 1.3, 0.08, M.fabric, { r: 0.04, seg: 3 }), -1.25 + i * 0.5, 0.95, s.back + 0.05));
  head.add(at(box(3.4, 0.05, 0.12, M.wood), 0, 1.65, s.back + 0.07));
  root.add(head);
  const bed = group("BED");
  bed.add(at(box(2.0, 0.28, 2.15, M.wood, { r: 0.02 }), 0, 0.17, 0));
  bed.add(at(box(1.9, 0.22, 2.0, M.ceramic, { r: 0.08, seg: 3 }), 0, 0.42, 0.02));
  const duvet = box(1.98, 0.12, 1.45, M.fabric, { r: 0.06, seg: 3 });
  bed.add(at(duvet, 0, 0.56, 0.32));
  const throwB = box(2.02, 0.06, 0.55, M.fabricAccent, { r: 0.03, seg: 2 });
  bed.add(at(throwB, 0, 0.62, 0.7));
  [-0.48, 0.48].forEach((x) => bed.add(at(box(0.8, 0.16, 0.42, M.ceramic, { r: 0.08, seg: 4 }), x, 0.62, -0.75)));
  [-0.3, 0.32].forEach((x, i) => {
    const p = box(0.55, 0.32, 0.12, i ? M.leather : M.fabricAccent, { r: 0.06, seg: 4 });
    p.rotation.x = -0.25;
    bed.add(at(p, x, 0.72, -0.5));
  });
  bed.position.set(0, 0, s.back + 1.15);
  root.add(bed);
  [-1.45, 1.45].forEach((x, i) => {
    const n = group(`NIGHTSTAND_${i}`);
    n.add(at(box(0.5, 0.45, 0.42, M.wood, { r: 0.015 }), 0, 0.32, 0));
    n.add(at(box(0.5, 0.1, 0.42, M.blackMetal), 0, 0.05, 0));
    n.add(at(cyl(0.07, 0.09, 0.32, M.ceramicDark, 24), 0.08, 0.71, 0));
    const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.17, 0.2, 32, 1, true), M.lampShade);
    n.add(at(shade, 0.08, 0.95, 0));
    n.position.set(x, 0, s.back + 0.35);
    root.add(n);
  });
  // wardrobe with fluted doors on the right
  const ward = group("WARDROBE");
  ward.add(at(box(0.62, 2.6, 2.4, M.wood), 0, 1.3, 0));
  for (let i = 0; i < 16; i++) ward.add(at(box(0.03, 2.5, 0.12, M.woodPanel), -0.32, 1.3, -1.12 + i * 0.15));
  ward.add(at(box(0.02, 0.5, 0.02, M.brass), -0.35, 1.2, -0.05));
  ward.position.set(s.x1 - 0.32, 0, s.back + 2.0);
  root.add(ward);
  const bench = group("BENCH");
  bench.add(at(box(1.4, 0.12, 0.42, M.leather, { r: 0.04, seg: 3 }), 0, 0.44, 0));
  [-0.6, 0.6].forEach((x) => bench.add(at(box(0.04, 0.38, 0.38, M.brass), x, 0.19, 0)));
  bench.position.set(0, 0, s.back + 2.55);
  root.add(bench);
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.4), M.rug);
  rug.rotation.x = -Math.PI / 2;
  rug.receiveShadow = true;
  root.add(at(rug, 0, 0.008, s.back + 2.1));
  root.add(at(buildPlant(M, "PLANT_BEDROOM", 0.95), s.x0 + 0.5, 0, s.back + 0.5));
  root.add(at(buildLoungeChair(M), s.x0 + 0.9, 0, s.back + 3.6));
  root.children.at(-1).rotation.y = 0.7;
  root.add(curtainSet(M, s.x0 + 0.15, s.back, s.front, s.h));
  const a = art(M, "#c9a98a", 1.0, 0.7);
  root.add(at(a, 0, 2.15, s.back + 0.03));
  root.add(pendant(M, -1.45, s.h, s.back + 0.35, 1.3, 0.12), pendant(M, 1.45, s.h, s.back + 0.35, 1.3, 0.12));
  finalize(root, M);
  return {
    root, M, kind: "bedroom",
    cams: {
      main: [[2.6, 1.55, 2.6], [-0.4, 0.8, s.back + 1.2]],
      wide: [[0.4, 1.7, 3.6], [0, 0.9, s.back + 1.2]],
      detail: [[-0.9, 1.0, s.back + 3.0], [0.5, 0.65, s.back + 0.6]],
    },
  };
}

// ---------------- Kitchen ----------------
export function kitchen() {
  const M = createMaterials();
  const s = shell(M, { w: 7.2, d: 5.6, h: 2.9, windowSide: "right" });
  const root = group("ROOM_ROOT", s.root);
  const backZ = s.back + 0.32;
  const run = group("KITCHEN_RUN");
  // base cabinets + worktop + backsplash along the back wall
  run.add(at(box(5.2, 0.82, 0.62, M.wood, { r: 0.008 }), -0.6, 0.47, backZ));
  run.add(at(box(5.2, 0.08, 0.62, M.blackMetal), -0.6, 0.04, backZ));
  for (let i = 0; i < 8; i++) run.add(at(box(0.008, 0.78, 0.01, M.blackMetal), -3.2 + 0.65 * (i + 0.5), 0.47, backZ + 0.315));
  run.add(at(box(5.24, 0.04, 0.66, M.stoneTop), -0.6, 0.9, backZ + 0.02));
  run.add(at(box(5.2, 0.7, 0.02, M.stoneTop), -0.6, 1.27, s.back + 0.01));
  // tall units + oven
  run.add(at(box(1.4, 2.4, 0.64, M.wood), 2.6, 1.2, backZ));
  run.add(at(box(0.6, 0.6, 0.02, M.tvScreen), 2.3, 1.25, backZ + 0.33));
  // open shelf + hood
  run.add(at(box(2.2, 0.05, 0.3, M.wood), -2.2, 1.85, s.back + 0.15));
  ["ceramic", "ceramicDark", "ceramic"].forEach((m, i) => run.add(at(cyl(0.07, 0.07, 0.2 + i * 0.05, M[m], 20), -2.9 + i * 0.35, 1.98, s.back + 0.15)));
  run.add(at(box(0.9, 0.9, 0.5, M.wall), 0.4, 2.35, s.back + 0.25));
  // sink
  run.add(at(box(0.6, 0.02, 0.42, M.blackMetal), -1.6, 0.925, backZ));
  run.add(at(cyl(0.012, 0.012, 0.35, M.brass, 10), -1.6, 1.1, backZ - 0.2));
  root.add(run);
  // island with waterfall stone ends
  const island = group("ISLAND");
  island.add(at(box(2.6, 0.05, 1.0, M.stoneTop), 0, 0.92, 0));
  island.add(at(box(0.05, 0.92, 1.0, M.stoneTop), -1.275, 0.46, 0));
  island.add(at(box(0.05, 0.92, 1.0, M.stoneTop), 1.275, 0.46, 0));
  island.add(at(box(2.5, 0.85, 0.7, M.wood), 0, 0.45, -0.12));
  island.add(at(cyl(0.18, 0.12, 0.12, M.ceramicDark, 32), 0.6, 1.0, 0.1));
  island.position.set(-0.4, 0, s.back + 2.6);
  root.add(island);
  for (let i = 0; i < 3; i++) {
    const st = group(`STOOL_${i}`);
    st.add(at(cyl(0.2, 0.2, 0.06, M.leather, 32), 0, 0.68, 0));
    st.add(at(cyl(0.02, 0.02, 0.66, M.brass, 10), 0, 0.33, 0));
    st.add(at(cyl(0.18, 0.18, 0.02, M.brass, 28), 0, 0.01, 0));
    st.position.set(-1.2 + i * 0.8, 0, s.back + 3.35);
    root.add(st);
  }
  [-1.1, -0.4, 0.3].forEach((x) => root.add(pendant(M, x, s.h, s.back + 2.6, 1.05, 0.13)));
  root.add(at(buildPlant(M, "PLANT_KITCHEN", 0.85), s.x1 - 0.5, 0, s.back + 4.6));
  // small dining nook
  const { table, chairs } = buildDining(M);
  table.scale.setScalar(0.75);
  chairs.scale.setScalar(0.75);
  table.position.set(2.4, 0, s.back + 3.6);
  chairs.position.copy(table.position);
  table.rotation.y = chairs.rotation.y = Math.PI / 2;
  root.add(table, chairs);
  finalize(root, M);
  return {
    root, M, kind: "kitchen",
    cams: {
      main: [[2.4, 1.7, 2.4], [-0.8, 0.95, s.back + 1.2]],
      wide: [[-0.2, 1.85, 3.2], [-0.2, 1.0, s.back + 1.0]],
      detail: [[-2.6, 1.35, s.back + 3.4], [-0.2, 0.9, s.back + 2.3]],
    },
  };
}

// ---------------- Bathroom ----------------
export function bathroom() {
  const M = createMaterials();
  // marble walls for a spa feel
  const wallStone = M.stoneTop.clone();
  wallStone.map = M.stoneFloor.map;
  wallStone.roughnessMap = M.stoneFloor.roughnessMap;
  wallStone.color.set("#efe9e1");
  M.wallStone = wallStone;
  const s = shell(M, { w: 5.2, d: 4.6, h: 2.8, windowSide: "left", backMat: "wallStone", floor: "stoneFloor" });
  const root = group("ROOM_ROOT", s.root);
  // freestanding tub along the window wall
  const tub = group("BATHTUB");
  tub.add(at(box(1.75, 0.58, 0.82, M.ceramic, { r: 0.09, seg: 4 }), 0, 0.29, 0));
  tub.add(at(box(1.55, 0.04, 0.62, M.ceramicDark, { r: 0.02 }), 0, 0.56, 0));
  const water = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.58), new THREE.MeshPhysicalMaterial({ color: "#d6e2e4", roughness: 0.03, transparent: true, opacity: 0.85 }));
  water.rotation.x = -Math.PI / 2;
  tub.add(at(water, 0, 0.585, 0));
  const spout = new THREE.Mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 1.0, 0), new THREE.Vector3(-0.25, 0.95, 0)), 20, 0.014, 8), M.brass);
  tub.add(at(spout, 1.05, 0, 0));
  tub.rotation.y = Math.PI / 2;
  tub.position.set(s.x0 + 0.85, 0, s.back + 2.3);
  root.add(tub);
  // double vanity on the back wall with a wide mirror
  const vanity = group("VANITY");
  vanity.add(at(box(2.0, 0.45, 0.5, M.wood, { r: 0.01 }), 0, 0.72, 0));
  vanity.add(at(box(2.04, 0.04, 0.54, M.stoneTop), 0, 0.965, 0));
  [-0.5, 0.5].forEach((x) => {
    vanity.add(at(cyl(0.2, 0.15, 0.13, M.ceramic, 32), x, 1.05, 0.02));
    vanity.add(at(cyl(0.012, 0.012, 0.3, M.brass, 10), x, 1.15, -0.2));
  });
  const mirror = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 1.0), new THREE.MeshStandardMaterial({ color: "#d7dde0", metalness: 1, roughness: 0.05 }));
  vanity.add(at(mirror, 0, 1.78, -0.235));
  vanity.add(at(box(1.96, 0.02, 0.02, M.brass), 0, 2.3, -0.23));
  vanity.position.set(0.4, 0, s.back + 0.26);
  root.add(vanity);
  // walk-in shower in the right corner
  const shower = group("SHOWER");
  const glassPanel = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 2.2), M.glass);
  glassPanel.rotation.y = Math.PI / 2;
  shower.add(at(glassPanel, 0, 1.1, 0));
  shower.add(at(box(0.02, 0.02, 1.32, M.brass), 0, 2.2, 0));
  shower.add(at(cyl(0.16, 0.16, 0.015, M.brass, 32), 0.6, 2.35, -0.3));
  shower.add(at(box(0.6, 0.012, 0.02, M.brass), 0.9, 2.42, -0.3));
  shower.add(at(box(1.0, 0.02, 1.3, M.stoneTop), 0.5, 0.01, 0));
  shower.position.set(s.x1 - 1.1, 0, s.back + 0.75);
  root.add(shower);
  const ladder = group("TOWEL_LADDER");
  [-0.2, 0.2].forEach((x) => ladder.add(at(box(0.025, 1.6, 0.025, M.wood), x, 0.8, 0)));
  for (let i = 0; i < 4; i++) ladder.add(at(box(0.42, 0.02, 0.02, M.wood), 0, 0.4 + i * 0.35, 0));
  ladder.add(at(box(0.38, 0.5, 0.02, M.fabricAccent, { r: 0.01 }), 0, 1.1, 0.03));
  ladder.rotation.x = -0.12;
  ladder.position.set(-1.25, 0, s.back + 0.18);
  root.add(ladder);
  root.add(at(buildPlant(M, "PLANT_BATH", 0.7), s.x0 + 0.45, 0, s.back + 2.6));
  const stool = group("STOOL");
  stool.add(at(cyl(0.18, 0.2, 0.42, M.wood, 32), 0, 0.21, 0));
  stool.position.set(s.x0 + 1.55, 0, s.back + 3.1);
  root.add(stool);
  root.add(curtainSet(M, s.x0 + 0.15, s.back, s.front, s.h));
  finalize(root, M);
  return {
    root, M, kind: "bathroom",
    cams: {
      main: [[1.9, 1.6, 1.4], [-0.9, 0.9, s.back + 1.1]],
      wide: [[0.2, 1.7, 2.6], [0, 1.1, s.back + 0.8]],
      detail: [[1.4, 1.3, s.back + 3.0], [-1.6, 0.6, s.back + 2.1]],
    },
  };
}

// ---------------- Home office ----------------
export function office() {
  const M = createMaterials();
  const s = shell(M, { w: 6.0, d: 5.0, h: 2.9, windowSide: "left" });
  const root = group("ROOM_ROOT", s.root);
  // library wall
  const shelf = group("BOOKSHELF");
  const cols = 6, rows = 5, cw = 0.75, rh = 0.48;
  for (let c = 0; c <= cols; c++) shelf.add(at(box(0.03, rows * rh, 0.36, M.wood), -((cols * cw) / 2) + c * cw, (rows * rh) / 2, 0));
  for (let r = 0; r <= rows; r++) shelf.add(at(box(cols * cw, 0.03, 0.36, M.wood), 0, r * rh, 0));
  const rnd = mulberry(77);
  for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {
    if (rnd() < 0.25) { shelf.add(at(cyl(0.06, 0.08, 0.22, rnd() < 0.5 ? M.ceramic : M.ceramicDark, 20), -((cols * cw) / 2) + c * cw + 0.38, r * rh + 0.13, 0)); continue; }
    let x = -((cols * cw) / 2) + c * cw + 0.06;
    const n = 6 + Math.floor(rnd() * 8);
    for (let b = 0; b < n && x < -((cols * cw) / 2) + (c + 1) * cw - 0.08; b++) {
      const bw = 0.03 + rnd() * 0.03, bh = 0.26 + rnd() * 0.14;
      shelf.add(at(box(bw, bh, 0.24, M.books[Math.floor(rnd() * M.books.length)]), x + bw / 2, r * rh + 0.015 + bh / 2, 0.02));
      x += bw + 0.004;
    }
  }
  shelf.position.set(0.3, 0, s.back + 0.2);
  root.add(shelf);
  const desk = group("DESK");
  desk.add(at(box(1.9, 0.045, 0.85, M.wood, { r: 0.01 }), 0, 0.74, 0));
  [-0.85, 0.85].forEach((x) => desk.add(at(box(0.05, 0.72, 0.75, M.blackMetal), x, 0.36, 0)));
  const monitor = group("MONITOR");
  monitor.add(at(box(0.8, 0.47, 0.03, M.blackMetal, { r: 0.005 }), 0, 1.12, 0));
  monitor.add(at(box(0.76, 0.43, 0.005, M.tvScreen), 0, 1.12, 0.018));
  monitor.add(at(box(0.05, 0.3, 0.05, M.blackMetal), 0, 0.88, -0.05));
  desk.add(at(monitor, 0.15, 0, -0.2));
  desk.add(at(box(0.32, 0.02, 0.24, M.books[2]), -0.55, 0.775, 0.05));
  const lampArm = new THREE.Mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(new THREE.Vector3(0, 0.76, 0), new THREE.Vector3(0, 1.3, 0.1), new THREE.Vector3(0.3, 1.2, 0.2)), 20, 0.01, 6), M.brass);
  desk.add(at(lampArm, -0.75, 0, -0.25));
  desk.position.set(-0.3, 0, s.back + 2.3);
  desk.rotation.y = 0;
  root.add(desk);
  const chair = group("TASK_CHAIR");
  chair.add(at(box(0.52, 0.08, 0.5, M.fabric, { r: 0.03 }), 0, 0.48, 0));
  const back = box(0.5, 0.55, 0.06, M.fabric, { r: 0.03 });
  back.rotation.x = 0.12;
  chair.add(at(back, 0, 0.82, 0.24));
  chair.add(at(cyl(0.03, 0.03, 0.4, M.blackMetal, 10), 0, 0.25, 0));
  chair.add(at(cyl(0.3, 0.3, 0.03, M.blackMetal, 5), 0, 0.04, 0));
  chair.position.set(-0.3, 0, s.back + 2.95);
  chair.rotation.y = 0.2;
  root.add(chair);
  root.add(at(buildLoungeChair(M), s.x1 - 1.0, 0, s.back + 3.2));
  root.children.at(-1).rotation.y = -2.3;
  root.add(at(buildSideTable(M, "SIDE"), s.x1 - 0.45, 0, s.back + 2.5));
  root.add(at(buildPlant(M, "PLANT_OFFICE", 1.0), s.x0 + 0.5, 0, s.back + 0.6));
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 2.2), M.rug);
  rug.rotation.x = -Math.PI / 2;
  root.add(at(rug, -0.2, 0.008, s.back + 2.6));
  root.add(curtainSet(M, s.x0 + 0.15, s.back, s.front, s.h));
  root.add(pendant(M, -0.3, s.h, s.back + 2.3, 1.1, 0.18, "blackMetal"));
  finalize(root, M);
  return {
    root, M, kind: "office",
    cams: {
      main: [[2.2, 1.5, 1.6], [-0.6, 0.95, s.back + 1.4]],
      wide: [[0.2, 1.6, 2.6], [0, 1.1, s.back + 0.8]],
      detail: [[-2.0, 1.25, s.back + 3.6], [0.2, 0.9, s.back + 1.6]],
    },
  };
}

// ---------------- Dining room ----------------
export function dining() {
  const M = createMaterials();
  const s = shell(M, { w: 6.4, d: 5.2, h: 3.0, windowSide: "right", backMat: "woodPanel" });
  const root = group("ROOM_ROOT", s.root);
  const { table, chairs } = buildDining(M);
  table.position.set(-0.2, 0, s.back + 2.5);
  chairs.position.copy(table.position);
  root.add(table, chairs);
  const sideboard = group("SIDEBOARD");
  sideboard.add(at(box(2.4, 0.75, 0.48, M.wood, { r: 0.01 }), 0, 0.5, 0));
  sideboard.add(at(box(2.4, 0.12, 0.42, M.blackMetal), 0, 0.06, 0));
  sideboard.add(at(cyl(0.08, 0.12, 0.42, M.ceramicDark, 24), 0.7, 1.08, 0));
  sideboard.add(at(cyl(0.06, 0.06, 0.25, M.ceramic, 24), 0.9, 1.0, 0.05));
  sideboard.position.set(-0.2, 0, s.back + 0.3);
  root.add(sideboard);
  const a = art(M, "#b07a5c", 1.6, 1.0);
  root.add(at(a, -0.2, 1.75, s.back + 0.06));
  // linear chandelier
  const bar = group("CHANDELIER");
  bar.add(at(box(1.8, 0.04, 0.06, M.brass), 0, -1.0, 0));
  [-0.85, 0.85].forEach((x) => bar.add(at(cyl(0.004, 0.004, 1.0, M.blackMetal, 6), x, -0.5, 0)));
  for (let i = 0; i < 7; i++) bar.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 8), M.lampShade), -0.75 + i * 0.25, -1.06, 0));
  bar.position.set(-0.2, s.h, s.back + 2.5);
  root.add(bar);
  root.add(at(buildPlant(M, "PLANT_DINING", 1.1), s.x0 + 0.55, 0, s.back + 0.6));
  root.add(at(buildPlant(M, "PLANT_DINING_2", 0.8), s.x1 - 0.5, 0, s.back + 4.5));
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 2.6), M.rug);
  rug.rotation.x = -Math.PI / 2;
  root.add(at(rug, -0.2, 0.008, s.back + 2.5));
  finalize(root, M);
  return {
    root, M, kind: "dining",
    cams: {
      main: [[2.2, 1.6, 2.2], [-0.6, 0.85, s.back + 1.8]],
      wide: [[-0.2, 1.75, 3.0], [-0.2, 1.0, s.back + 1.2]],
      detail: [[-2.4, 1.2, s.back + 3.8], [0.2, 0.8, s.back + 2.2]],
    },
  };
}

function finalize(root, M) {
  const density = new Map([[M.wood, 0.9], [M.fabric, 0.5], [M.fabricAccent, 0.5], [M.stoneTop, 1.4], [M.leather, 0.6], [M.woodPanel, 2.4]]);
  root.traverse((o) => {
    if (o.isMesh && density.has(o.material)) boxUV(o.geometry, density.get(o.material));
  });
  root.userData.finishTargets = { wood: [M.wood, M.woodPanel], stone: [M.stoneFloor], fabric: [M.fabric], walls: [M.wall] };
}

export const ROOM_BUILDERS = { bedroom, kitchen, bathroom, office, dining };

// Apply a set of finishes ({wood:'walnut', stone:'travertine', ...}) to a room's shared materials.
export function applyFinishes(targets, finishes) {
  Object.entries(finishes).forEach(([cat, key]) => {
    const opt = VARIANTS[cat]?.options[key];
    if (!opt || !targets[cat]) return;
    targets[cat].forEach((m) => {
      m.color.set(opt.color);
      if (opt.roughness != null) m.roughness = opt.roughness;
    });
  });
}

export { tex };
