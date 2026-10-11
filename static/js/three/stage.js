// Shared renderer/scene/lighting for HOUSEMAX 3D pages. Renders on demand to save battery.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { VARIANTS } from "./room.js";

export function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGL2RenderingContext && c.getContext("webgl2"));
  } catch (e) {
    return false;
  }
}

// Rough device tiering so phones and low-end laptops get a lighter render.
export function qualityTier() {
  const mem = navigator.deviceMemory || 4;
  const small = Math.min(window.innerWidth, window.innerHeight) < 600;
  if (small || mem <= 2) return "low";
  if (mem <= 4 || window.devicePixelRatio > 2) return "medium";
  return "high";
}

export function createStage(canvas, { quality = qualityTier(), background = "#efe8de", preserveDrawingBuffer = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: quality !== "low", alpha: false, preserveDrawingBuffer, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, quality === "high" ? 2 : 1.5));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = quality !== "low";
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(background);
  scene.fog = new THREE.Fog(background, 18, 40);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;

  const camera = new THREE.PerspectiveCamera(42, 1, 0.05, 80);

  // Lighting: one shadow-casting "sun" through the window wall, a sky fill and two warm interior pools.
  const hemi = new THREE.HemisphereLight("#f6efe6", "#b9a894", 0.55);
  const sun = new THREE.DirectionalLight("#fff1dc", 2.6);
  sun.position.set(-12, 7.5, -0.5);
  sun.target.position.set(0, 0, -1.2);
  sun.castShadow = renderer.shadowMap.enabled;
  sun.shadow.mapSize.set(quality === "high" ? 2048 : 1024, quality === "high" ? 2048 : 1024);
  Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 6, bottom: -6, near: 1, far: 30 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  const warmA = new THREE.PointLight(VARIANTS.light.options.warm.color, 6, 7, 2);
  warmA.position.set(-1.6, 2.7, -1.4);
  const warmB = new THREE.PointLight(VARIANTS.light.options.warm.color, 4, 5, 2);
  warmB.position.set(3.4, 1.7, -1.3);
  const lampLight = new THREE.PointLight("#ffcf96", 0, 4, 2);
  lampLight.position.set(-3.3, 1.7, 0.6);
  scene.add(hemi, sun, sun.target, warmA, warmB, lampLight);
  const lights = { hemi, sun, warmA, warmB, lampLight };

  let needsRender = true;
  const invalidate = () => { needsRender = true; };
  function resize() {
    const w = canvas.clientWidth || canvas.parentElement.clientWidth;
    const h = canvas.clientHeight || canvas.parentElement.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(h, 1);
    // keep the composition on narrow screens by widening the lens
    camera.fov = camera.aspect < 0.9 ? 58 : camera.aspect < 1.3 ? 50 : 42;
    camera.updateProjectionMatrix();
    invalidate();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

  const tickers = new Set();
  let running = true, last = performance.now();
  function frame(now) {
    if (!running) return;
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;
    let animating = false;
    tickers.forEach((fn) => { if (fn(dt, now / 1000)) animating = true; });
    if (needsRender || animating) {
      renderer.render(scene, camera);
      needsRender = false;
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // pause when the tab is hidden; resume on return
  document.addEventListener("visibilitychange", () => {
    running = !document.hidden;
    if (running) { last = performance.now(); invalidate(); requestAnimationFrame(frame); }
  });

  function setLightTone(key, intensity = 1) {
    const opt = VARIANTS.light.options[key] || VARIANTS.light.options.warm;
    [warmA, warmB].forEach((l) => l.color.set(opt.color));
    lampLight.color.set(opt.color);
    sun.color.set(key === "cool" ? "#eef3ff" : "#fff1dc");
    hemi.intensity = 0.55 * intensity;
    invalidate();
  }

  function dispose() {
    running = false;
    ro.disconnect();
    renderer.dispose();
    pmrem.dispose();
  }

  return { renderer, scene, camera, lights, invalidate, tickers, setLightTone, resize, dispose, quality };
}

const _c1 = new THREE.Color(), _c2 = new THREE.Color();
export function blendLightTone(stage, fromKey, toKey, t) {
  const a = VARIANTS.light.options[fromKey], b = VARIANTS.light.options[toKey];
  _c1.set(a.color); _c2.set(b.color);
  const c = _c1.lerp(_c2, t);
  [stage.lights.warmA, stage.lights.warmB, stage.lights.lampLight].forEach((l) => l.color.copy(c));
  stage.invalidate();
}

// Project a world-space empty to CSS pixel coordinates inside the canvas.
const _v = new THREE.Vector3();
export function toScreen(obj, camera, canvas) {
  obj.getWorldPosition(_v).project(camera);
  return { x: (_v.x * 0.5 + 0.5) * canvas.clientWidth, y: (-_v.y * 0.5 + 0.5) * canvas.clientHeight, visible: _v.z < 1 && _v.z > -1 };
}
