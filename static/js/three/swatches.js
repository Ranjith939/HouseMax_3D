// Draw material swatches with the same procedural textures the 3D rooms use, tinted by the finish colour.
import { swatchCanvas } from "./textures.js";

const PATTERN = { wood: "wood", planks: "planks", marble: "marble", fabric: "fabric", plaster: "plaster", concrete: "concrete", terrazzo: "terrazzo" };

const cache = new Map(); // one generated texture per pattern, tinted per finish
function source(pattern) {
  if (!cache.has(pattern)) cache.set(pattern, swatchCanvas(pattern, 384, pattern.length * 7));
  return cache.get(pattern);
}

function draw(canvas) {
  const g = canvas.getContext("2d");
  const { swatch, color, metal } = canvas.dataset;
  const w = canvas.width, h = canvas.height;
  const src = PATTERN[swatch] && source(PATTERN[swatch]);
  if (src) {
    g.drawImage(src, 0, 0, w, h);
    g.globalCompositeOperation = "multiply";
    g.fillStyle = color;
    g.fillRect(0, 0, w, h);
    g.globalCompositeOperation = "source-over";
  } else {
    // solid / metal: base colour with a soft directional sheen
    g.fillStyle = color;
    g.fillRect(0, 0, w, h);
    const grad = g.createLinearGradient(0, 0, w, h);
    const m = Number(metal) || 0;
    grad.addColorStop(0, `rgba(255,255,255,${0.12 + m * 0.25})`);
    grad.addColorStop(0.45, "rgba(255,255,255,0)");
    grad.addColorStop(0.7, `rgba(0,0,0,${0.08 + m * 0.15})`);
    grad.addColorStop(1, `rgba(255,255,255,${0.05 + m * 0.15})`);
    g.fillStyle = grad;
    g.fillRect(0, 0, w, h);
    if (m > 0.5) { // brushed lines
      g.globalAlpha = 0.06;
      for (let y = 0; y < h; y += 2) { g.fillStyle = y % 4 ? "#fff" : "#000"; g.fillRect(0, y, w, 1); }
      g.globalAlpha = 1;
    }
  }
  canvas.dataset.drawn = "1";
}

const io = new IntersectionObserver((entries) => {
  entries.forEach((e) => { if (e.isIntersecting) { io.unobserve(e.target); requestAnimationFrame(() => draw(e.target)); } });
}, { rootMargin: "200px" });
document.querySelectorAll("canvas[data-swatch]").forEach((c) => io.observe(c));
