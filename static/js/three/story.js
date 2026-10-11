// Homepage scroll story: an empty architectural shell becomes a finished HOUSEMAX interior.
// One GSAP timeline, scrubbed by one ScrollTrigger, drives a plain `state` object; applyState()
// derives every transform/material/light from that state. Because the scene is a pure function of
// scroll progress, fast scrolling, scrolling backwards, refreshes and resizes all stay in sync.
import * as THREE from "three";
import { createRoom, VARIANTS } from "./room.js";
import { createStage, webglAvailable, qualityTier, toScreen } from "./stage.js";

const section = document.querySelector("[data-story]");
const capture = new URLSearchParams(location.search).has("story-capture");

function canRun3D() {
  if (capture) return true;
  if (!webglAvailable()) return false;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return false;
  if (window.innerWidth < 768 || qualityTier() === "low") return false;
  return !!(window.gsap && window.ScrollTrigger);
}

const lerp = THREE.MathUtils.lerp;
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const ease = (t) => t * t * (3 - 2 * t);
const segment = (v, a, b) => clamp01((v - a) / (b - a)); // 0..1 within [a, b]

// Camera path through the scene (positions + look-at targets), sampled by overall progress.
const CAM_POS = [[0.6, 2.1, 12.5], [0.4, 1.8, 7.0], [2.4, 1.85, 4.8], [3.3, 1.75, 3.9], [1.2, 1.45, 2.4], [0.9, 2.0, 3.6], [5.0, 3.4, 9.6]];
const CAM_TGT = [[0, 1.4, -1.5], [-0.4, 1.3, -1.8], [-1.0, 1.2, -2.0], [-1.6, 0.95, -1.9], [-2.0, 0.7, -1.0], [-1.2, 1.2, -1.2], [-0.6, 0.9, -1.6]];
const posCurve = new THREE.CatmullRomCurve3(CAM_POS.map((p) => new THREE.Vector3(...p)), false, "centripetal");
const tgtCurve = new THREE.CatmullRomCurve3(CAM_TGT.map((p) => new THREE.Vector3(...p)), false, "centripetal");

async function init() {
  const sticky = section.querySelector("[data-story-stage]");
  const canvas = sticky.querySelector("canvas");
  section.classList.add("story--3d");
  await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 20)));

  const stage = createStage(canvas, { preserveDrawingBuffer: capture, background: "#ece5da" });
  const room = createRoom();
  stage.scene.add(room.root);
  const { byName, parts, materials: M } = room;

  // remember final transforms so every frame can be derived from them
  const furniture = ["SOFA", "COFFEE_TABLE", "LOUNGE_CHAIR", "SIDE_TABLE", "TV_CONSOLE", "DINING_TABLE", "DINING_CHAIRS", "FLOOR_LAMP", "RUG", "PLANTS", "VASES", "DECORATIVE_OBJECTS", "CURTAINS"]
    .map((n) => byName[n]).filter(Boolean);
  furniture.forEach((o, i) => { o.userData.home = o.position.clone(); o.userData.homeRot = o.rotation.y; o.userData.order = i; });
  const center = new THREE.Vector3(-0.5, 0, -1.4);
  const panels = byName.WALL_PANELS, frames = byName.WINDOW_FRAMES, glass = byName.WINDOW_GLASS;
  const floorFinish = byName.FLOOR_FINISH, drop = byName.FALSE_CEILING, downlights = byName.CEILING_LIGHTS;
  const staircase = byName.STAIRCASE, doors = byName.DOORS;
  const blueMat = room.blueprint.userData.material, gridMat = room.blueprint.children[0].material;
  const uiPanels = room.ui.children, cards = room.cards.children;
  const [hlLine, hlDot] = room.highlight.userData.materials;

  const A = { wood: "oak", stone: "marble", fabric: "linen", light: "warm" };
  const B = { wood: "walnut", stone: "travertine", fabric: "charcoal", light: "cool" };
  const C = { wood: "walnut", stone: "travertine", fabric: "linen", light: "warm" };
  const col = (cat, key) => new THREE.Color(VARIANTS[cat].options[key].color);
  const rough = (cat, key) => VARIANTS[cat].options[key].roughness;
  const tmp = new THREE.Color();
  function mixFinish(cat, mats, a, b, t) {
    tmp.copy(col(cat, a)).lerp(col(cat, b), t);
    mats.forEach((m) => {
      m.color.copy(tmp);
      if (rough(cat, a) != null) m.roughness = lerp(rough(cat, a), rough(cat, b), t);
    });
  }
  const lightCol = (k) => new THREE.Color(VARIANTS.light.options[k].color);

  const labels = [...section.querySelectorAll("[data-point]")];
  const sceneEls = [...section.querySelectorAll("[data-scene]")];
  const dots = [...section.querySelectorAll("[data-dot]")];
  const state = { p: 0 };

  function applyState() {
    const p = state.p; // 0..6, one unit per scene
    const structure = ease(segment(p, 0.9, 2.0));
    const assemble = segment(p, 1.9, 3.0);
    const mats = segment(p, 3.0, 4.0);
    const ai = ease(segment(p, 4.0, 4.5)) * (1 - ease(segment(p, 5.0, 5.5)));
    const finish = ease(segment(p, 5.0, 6.0));
    const blueprint = (1 - ease(segment(p, 1.2, 2.6))) * 0.85 + ai * 0.35;

    // camera
    const k = clamp01(p / 6);
    posCurve.getPointAt(k, stage.camera.position);
    stage.camera.lookAt(tgtCurve.getPointAt(k, new THREE.Vector3()));

    // Scene 1-2: shell → structure
    panels.scale.y = Math.max(0.0001, structure);
    panels.visible = structure > 0.001;
    frames.scale.set(1, Math.max(0.0001, segment(structure, 0.1, 0.7)), 1);
    frames.visible = structure > 0.1;
    glass.visible = structure > 0.6;
    floorFinish.scale.y = Math.max(0.0001, segment(structure, 0.25, 1));
    floorFinish.position.z = -4.5 + 3.75 * floorFinish.scale.y; // grows out from the back wall
    floorFinish.visible = structure > 0.25;
    drop.position.y = ROOM_H - 0.17 + (1 - structure) * 0.6;
    drop.visible = structure > 0.05;
    downlights.visible = structure > 0.55;
    staircase.visible = structure > 0.35;
    staircase.children.forEach((c, i) => { c.visible = segment(structure, 0.35, 1) * 14 > i; });
    doors.visible = structure > 0.5;

    // Scene 3: furniture enters in sequence, settling with a small drop and turn
    const n = furniture.length;
    const float = ai * 0.18, spread = ai * 0.35;
    furniture.forEach((o) => {
      const i = o.userData.order;
      const t = ease(segment(assemble, (i / n) * 0.75, (i / n) * 0.75 + 0.25));
      o.visible = t > 0.001;
      const home = o.userData.home;
      const dir = tmpV.copy(home).sub(center).setY(0).normalize();
      o.position.set(home.x + dir.x * spread, home.y + (1 - t) * 0.9 + float * (0.6 + 0.4 * Math.sin(i * 1.7)), home.z + dir.z * spread);
      o.rotation.y = o.userData.homeRot + (1 - t) * 0.35;
    });

    // Scene 4: material comparison A → B, then settle on C
    const m1 = ease(segment(mats, 0.0, 0.5)), m2 = ease(segment(mats, 0.5, 1.0));
    const pick = (cat) => (m2 > 0 ? [B[cat], C[cat], m2] : [A[cat], B[cat], m1]);
    mixFinish("wood", room.finishTargets.wood, ...pick("wood"));
    mixFinish("stone", room.finishTargets.stone, ...pick("stone"));
    mixFinish("fabric", room.finishTargets.fabric, ...pick("fabric"));
    const [la, lb, lt] = pick("light");
    const lc = lightCol(la).lerp(lightCol(lb), lt);
    [stage.lights.warmA, stage.lights.warmB, stage.lights.lampLight].forEach((l) => l.color.copy(lc));

    // Scene 1 & 5: blueprint, AI interface, material cards, highlight
    blueMat.opacity = blueprint;
    gridMat.opacity = blueprint * 0.5;
    room.blueprint.visible = blueprint > 0.01;
    uiPanels.forEach((u, i) => {
      u.material.opacity = ai * 0.95;
      u.position.y = u.userData.base.y + (1 - ai) * -0.25 + Math.sin(i * 2.1) * 0.03;
      u.visible = ai > 0.01;
    });
    cards.forEach((c, i) => {
      c.material.opacity = ai;
      c.position.y = c.userData.base.y + (1 - ai) * 0.3 + Math.sin(i) * 0.04 * ai;
      c.visible = ai > 0.01;
    });
    hlLine.opacity = ai; hlDot.opacity = ai;
    room.highlight.visible = ai > 0.01;
    room.highlight.position.y = float * 0.8;

    // Scene 6: refined lighting for the reveal
    M.cove.opacity = 0.55 * Math.max(segment(structure, 0.6, 1) * 0.4, finish);
    M.lampShade.emissiveIntensity = 0.9 * finish + 0.2 * assemble;
    stage.lights.lampLight.intensity = 3 * finish;
    stage.lights.warmA.intensity = lerp(2, 6, Math.max(structure * 0.6, finish));
    stage.renderer.toneMappingExposure = lerp(0.95, 1.08, finish);
    stage.scene.environmentIntensity = lerp(0.45, 0.6, finish);

    // HTML: scene copy, progress dots, labels near the furniture during the AI scene
    const active = Math.min(5, Math.floor(p + 0.0001));
    sceneEls.forEach((el, i) => {
      const local = p - i;
      const o = i === 5 ? segment(local, -0.15, 0.25) : Math.min(segment(local, -0.15, 0.2), 1 - segment(local, 0.75, 1.0));
      el.style.opacity = o.toFixed(3);
      el.style.transform = `translateY(${(1 - o) * 16}px)`;
      el.inert = o < 0.5;
    });
    dots.forEach((d, i) => d.classList.toggle("is-active", i === active));
    labels.forEach((el) => {
      const pt = room.root.getObjectByName(el.dataset.point);
      const s = toScreen(pt, stage.camera, canvas);
      el.style.transform = `translate(${s.x}px, ${s.y}px)`;
      el.style.opacity = (ai * (s.visible ? 1 : 0)).toFixed(3);
    });
    stage.invalidate();
  }
  const tmpV = new THREE.Vector3();
  const ROOM_H = 3.1;

  window.__story = { setProgress(p) { state.p = p; applyState(); stage.renderer.render(stage.scene, stage.camera); }, stage, room };
  applyState();
  section.dataset.ready = "1";
  if (capture) return;

  const { gsap, ScrollTrigger } = window;
  gsap.registerPlugin(ScrollTrigger);
  gsap.ticker.lagSmoothing(0); // scrubbed timeline: always catch up to the real scroll position, even on slow frames
  const tl = gsap.timeline({
    defaults: { ease: "none" },
    scrollTrigger: { trigger: section, start: "top top", end: "bottom bottom", scrub: 0.8, invalidateOnRefresh: true },
    onUpdate: applyState,
  });
  tl.to(state, { p: 6, duration: 6 });
  // Keep the canvas in sync after layout changes (fonts, images above the section).
  window.addEventListener("load", () => ScrollTrigger.refresh());
}

if (section) {
  if (canRun3D()) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        io.disconnect();
        init().catch((err) => {
          console.error(err);
          section.classList.remove("story--3d");
        });
      }
    }, { rootMargin: "100% 0px" });
    io.observe(section);
  }
}
