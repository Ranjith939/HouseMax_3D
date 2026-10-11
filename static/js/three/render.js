// Dev-only still renderer (DEBUG): /dev/render?room=bedroom&cam=main&wood=walnut&mood=evening&empty=1
// Used by scripts/render_gallery.py to produce the original gallery and project imagery.
import * as THREE from "three";
import { createRoom, setFinish } from "./room.js";
import { ROOM_BUILDERS, applyFinishes } from "./rooms.js";
import { createStage } from "./stage.js";
import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";

const q = new URLSearchParams(location.search);
const canvas = document.querySelector("canvas");
const stage = createStage(canvas, { quality: "high", preserveDrawingBuffer: true, background: q.get("bg") || "#ece5da" });
const roomName = q.get("room") || "living";
const finishes = {};
["wood", "stone", "fabric", "walls"].forEach((k) => q.get(k) && (finishes[k] = q.get(k)));

let root, cams = {};
if (roomName === "living") {
  const room = createRoom();
  root = room.root;
  room.blueprint.visible = room.highlight.visible = room.ui.visible = room.cards.visible = false;
  room.materials.cove.opacity = 0.55;
  Object.entries(finishes).forEach(([k, v]) => setFinish(room, k, v));
  room.cams.children.forEach((e) => {
    if (!e.name.endsWith("_TARGET")) cams[e.name.replace("CAM_", "").toLowerCase()] = [e.position.toArray(), room.root.getObjectByName(`${e.name}_TARGET`).position.toArray()];
  });
  if (q.get("empty")) {
    // raw architectural shell: no furniture, finishes, panelling, stair or false ceiling
    room.parts.furniture.visible = room.parts.decoration.visible = room.parts.lighting.visible = false;
    ["FLOOR_FINISH", "WALL_PANELS", "STAIRCASE", "FALSE_CEILING", "DOORS", "WINDOW_GLASS"].forEach((n) => { room.byName[n].visible = false; });
    room.materials.cove.opacity = 0;
  }
} else {
  const built = ROOM_BUILDERS[roomName]();
  root = built.root;
  cams = built.cams;
  applyFinishes(root.userData.finishTargets, finishes);
  if (q.get("empty")) {
    root.children.forEach((c) => { if (c.name !== "ARCHITECTURE") c.visible = false; });
    const floor = root.getObjectByName("FLOOR");
    if (floor) floor.visible = false; // show the raw concrete slab
  }
}
stage.scene.add(root);

const mood = q.get("mood") || "day";
if (mood === "evening") {
  stage.scene.background.set("#4a4752");
  stage.scene.fog.color.set("#4a4752");
  stage.lights.sun.intensity = 0.35;
  stage.lights.sun.color.set("#ffb98a");
  stage.lights.hemi.intensity = 0.25;
  stage.lights.warmA.intensity = 9;
  stage.lights.warmB.intensity = 6;
  stage.lights.lampLight.intensity = 4;
  stage.scene.environmentIntensity = 0.32;
  stage.renderer.toneMappingExposure = 1.0;
  root.traverse((o) => { if (o.isMesh && o.material?.emissive && o.material.name !== "tv") { if (o.material.emissiveIntensity === 0) { o.material.emissiveIntensity = 1.1; } } });
} else if (q.get("light")) {
  stage.setLightTone(q.get("light"));
}

const camSpec = q.get("cam") || "main";
const [pos, tgt] = cams[camSpec] || cams.main || Object.values(cams)[0];
stage.camera.position.set(...pos);
stage.camera.lookAt(new THREE.Vector3(...tgt));
if (q.get("fov")) { stage.camera.fov = Number(q.get("fov")); stage.camera.updateProjectionMatrix(); }
stage.resize();
stage.camera.lookAt(new THREE.Vector3(...tgt));
stage.renderer.render(stage.scene, stage.camera);
async function exportGLB() {
  // Export the room hierarchy (ROOM_ROOT and all named groups) as binary glTF with embedded textures.
  root.updateMatrixWorld(true);
  // keep extras JSON-safe: drop runtime references (outline -> source mesh, cached clones, etc.)
  root.traverse((o) => {
    ["source", "clones", "originalMaterial", "home", "homeRot", "base"].forEach((k) => delete o.userData[k]);
  });
  const glb = await new GLTFExporter().parseAsync(root, { binary: true, maxTextureSize: 1024, onlyVisible: false });
  const bytes = new Uint8Array(glb);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}
window.__render = { done: true, exportGLB, toDataURL: () => { stage.renderer.render(stage.scene, stage.camera); return canvas.toDataURL("image/png"); } };
