// Interactive 3D Interior Explorer: orbit, camera presets, object selection, real finish changes.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { createRoom, setFinish, VARIANTS } from "./room.js";
import { createStage, webglAvailable, toScreen } from "./stage.js";

const root = document.querySelector("[data-explorer]");
const canvas = root.querySelector("canvas");
const panel = root.querySelector("[data-info-panel]");
const loading = root.querySelector("[data-loading]");
const fallback = root.querySelector("[data-fallback]");

function finishedState(room, stage) {
  room.blueprint.userData.material.opacity = 0;
  room.blueprint.children[0].material.opacity = 0;
  room.blueprint.visible = false;
  room.highlight.visible = false;
  room.ui.visible = false;
  room.cards.visible = false;
  room.materials.cove.opacity = 0.55;
  room.materials.lampShade.emissiveIntensity = 0.9;
  stage.lights.lampLight.intensity = 3;
}

async function main() {
  if (!webglAvailable()) {
    loading.hidden = true;
    fallback.hidden = false;
    return;
  }
  // let the loading overlay paint before the (synchronous) texture generation starts
  await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 30)));
  const stage = createStage(canvas);
  const room = createRoom();
  stage.scene.add(room.root);
  finishedState(room, stage);
  root.dataset.ready = "1";

  const controls = new OrbitControls(stage.camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 1.2;
  controls.maxDistance = 16;
  controls.maxPolarAngle = Math.PI * 0.49;
  controls.addEventListener("change", stage.invalidate);
  stage.tickers.add(() => controls.update());

  // Keep the orbit target inside the room
  const bounds = new THREE.Box3(new THREE.Vector3(-5.2, 0.2, -4.2), new THREE.Vector3(5.2, 2.6, 2.6));
  controls.addEventListener("change", () => bounds.clampPoint(controls.target, controls.target));

  // ---- camera presets (from CAMERA_TARGETS) with a short eased flight ----
  const cam = (name) => room.root.getObjectByName(name).position.clone();
  let flight = null;
  function flyTo(pos, target, dur = 1.1) {
    flight = { p0: stage.camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: target, t: 0, dur };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) flight.t = dur;
  }
  stage.tickers.add((dt) => {
    if (!flight) return false;
    flight.t = Math.min(flight.t + dt, flight.dur);
    const k = flight.t / flight.dur, e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    stage.camera.position.lerpVectors(flight.p0, flight.p1, e);
    controls.target.lerpVectors(flight.t0, flight.t1, e);
    if (k >= 1) flight = null;
    return true;
  });
  const preset = (key) => flyTo(cam(`CAM_${key}`), cam(`CAM_${key}_TARGET`));
  stage.camera.position.copy(cam("CAM_LIVING"));
  controls.target.copy(cam("CAM_LIVING_TARGET"));
  root.querySelectorAll("[data-preset]").forEach((b) => b.addEventListener("click", () => {
    root.querySelectorAll("[data-preset]").forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
    preset(b.dataset.preset);
  }));
  root.querySelector("[data-reset]").addEventListener("click", () => { preset("LIVING"); select(null); });
  root.querySelectorAll("[data-zoom]").forEach((b) => b.addEventListener("click", () => {
    const dir = stage.camera.position.clone().sub(controls.target);
    const len = THREE.MathUtils.clamp(dir.length() * (b.dataset.zoom === "in" ? 0.8 : 1.25), controls.minDistance, controls.maxDistance);
    flyTo(controls.target.clone().add(dir.setLength(len)), controls.target.clone(), 0.4);
  }));

  // ---- finishes: global (toolbar) and per-object (info panel) ----
  const params = new URLSearchParams(location.search);
  Object.keys(VARIANTS).forEach((cat) => {
    const key = params.get(cat);
    if (key && VARIANTS[cat].options[key]) applyGlobal(cat, key);
  });
  function applyGlobal(cat, key) {
    if (cat === "light") stage.setLightTone(key);
    else setFinish(room, cat, key);
    room.current[cat] = key;
    root.querySelectorAll(`[data-finish="${cat}"]`).forEach((b) => b.setAttribute("aria-pressed", b.dataset.key === key ? "true" : "false"));
    stage.invalidate();
  }
  root.querySelectorAll("[data-finish]").forEach((b) => {
    b.setAttribute("aria-pressed", room.current[b.dataset.finish] === b.dataset.key ? "true" : "false");
    b.addEventListener("click", () => applyGlobal(b.dataset.finish, b.dataset.key));
  });

  // Per-object customisation clones the shared material the first time, so only that piece changes.
  function customise(obj, cat, key) {
    if (cat === "light") { applyGlobal("light", key); return; }
    const shared = room.finishTargets[cat];
    const clones = ((obj.userData.clones ||= {})[cat] ||= {});
    obj.traverse((m) => {
      if (!m.isMesh) return;
      const original = m.userData.originalMaterial || m.material;
      if (!shared.includes(original)) return;
      m.userData.originalMaterial = original;
      clones[original.uuid] ||= original.clone();
      m.material = clones[original.uuid];
    });
    const targets = Object.values(clones);
    if (!targets.length) return;
    setFinish(room, cat, key, targets);
    obj.userData.finish = { ...(obj.userData.finish || {}), [cat]: key };
    stage.invalidate();
  }

  // ---- selection ----
  const selectables = [];
  room.root.traverse((o) => o.userData.selectable && selectables.push(o));
  const outlineMat = new THREE.LineBasicMaterial({ color: "#e66f4f", depthTest: false, transparent: true, opacity: 0.9 });
  let outline = null, selected = null;
  function select(obj) {
    if (outline) { stage.scene.remove(outline); outline.geometry.dispose(); outline = null; }
    selected = obj;
    root.querySelectorAll("[data-select]").forEach((b) => b.setAttribute("aria-pressed", obj && b.dataset.select === obj.name ? "true" : "false"));
    if (!obj) { panel.hidden = true; stage.invalidate(); return; }
    const bb = new THREE.Box3().setFromObject(obj);
    const size = bb.getSize(new THREE.Vector3()).addScalar(0.06), center = bb.getCenter(new THREE.Vector3());
    outline = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(size.x, size.y, size.z)), outlineMat);
    outline.position.copy(center);
    outline.renderOrder = 10;
    stage.scene.add(outline);
    renderPanel(obj);
    stage.invalidate();
  }
  function renderPanel(obj) {
    const info = obj.userData.info;
    panel.querySelector("[data-title]").textContent = info.title;
    panel.querySelector("[data-text]").textContent = info.text;
    const shop = panel.querySelector("[data-shop]");
    shop.href = `/shop?search=${encodeURIComponent(info.category)}`;
    shop.hidden = ["Architecture", "Wall finishes", "Flooring"].includes(info.category);
    const box = panel.querySelector("[data-finishes]");
    box.replaceChildren();
    info.finishes.forEach((cat) => {
      const fs = document.createElement("fieldset");
      fs.className = "space-y-2";
      const lg = document.createElement("legend");
      lg.className = "label";
      lg.textContent = VARIANTS[cat].label;
      fs.append(lg);
      const row = document.createElement("div");
      row.className = "flex flex-wrap gap-2";
      Object.entries(VARIANTS[cat].options).forEach(([key, opt]) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "swatch-btn";
        const active = (obj.userData.finish?.[cat] || room.current[cat]) === key;
        b.setAttribute("aria-pressed", active ? "true" : "false");
        b.innerHTML = `<span class="swatch-dot" style="background:${opt.color}"></span><span></span>`;
        b.lastChild.textContent = opt.label;
        b.addEventListener("click", () => {
          customise(obj, cat, key);
          row.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
        });
        row.append(b);
      });
      fs.append(row);
      box.append(fs);
    });
    panel.hidden = false;
  }
  const raycaster = new THREE.Raycaster(), pointer = new THREE.Vector2();
  let down = null;
  canvas.addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; });
  canvas.addEventListener("pointerup", (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return; // was a drag
    const r = canvas.getBoundingClientRect();
    pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    raycaster.setFromCamera(pointer, stage.camera);
    const hit = raycaster.intersectObjects(selectables, true).find((h) => h.object.visible && !h.object.material.transparent);
    let o = hit?.object;
    while (o && !o.userData.selectable) o = o.parent;
    select(o || null);
  });
  root.querySelectorAll("[data-select]").forEach((b) => b.addEventListener("click", () => {
    const obj = room.byName[b.dataset.select];
    select(obj);
    const bb = new THREE.Box3().setFromObject(obj), c = bb.getCenter(new THREE.Vector3());
    const r = bb.getSize(new THREE.Vector3()).length();
    const dir = stage.camera.position.clone().sub(controls.target).normalize();
    flyTo(c.clone().add(dir.multiplyScalar(Math.max(r * 1.4, 2.2))).setY(Math.max(c.y + 0.9, 1.2)), c);
  }));
  panel.querySelector("[data-close]").addEventListener("click", () => select(null));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") select(null); });

  // hover labels for interaction points (screen-space, updated each frame)
  const labels = [...root.querySelectorAll("[data-point]")];
  stage.tickers.add(() => {
    labels.forEach((el) => {
      const p = room.root.getObjectByName(el.dataset.point);
      if (!p) return;
      const s = toScreen(p, stage.camera, canvas);
      el.style.transform = `translate(${s.x}px, ${s.y}px)`;
      el.hidden = !s.visible;
    });
    return false;
  });

  loading.hidden = true;
  stage.invalidate();
  window.__housemax = { stage, room, select, preset };
}

main().catch((err) => {
  console.error(err);
  loading.hidden = true;
  fallback.hidden = false;
});
