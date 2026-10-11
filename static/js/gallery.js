// Gallery lightbox: full-screen <dialog> with keyboard + swipe navigation over the visible images.
(function () {
  "use strict";
  const dlg = document.getElementById("lightbox");
  if (!dlg) return;
  const img = dlg.querySelector("[data-lb-img]");
  let items = [], index = 0, lastFocus = null;

  function show(i) {
    index = (i + items.length) % items.length;
    const b = items[index];
    img.src = b.dataset.src;
    img.alt = b.querySelector("img").alt;
    dlg.querySelector("[data-lb-title]").textContent = b.dataset.title;
    dlg.querySelector("[data-lb-meta]").textContent = b.dataset.meta;
    dlg.querySelector("[data-lb-project]").href = b.dataset.project;
    dlg.querySelector("[data-lb-studio]").href = b.dataset.studio;
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-lightbox]");
    if (!b) return;
    items = [...document.querySelectorAll("[data-lightbox]")];
    lastFocus = b;
    show(items.indexOf(b));
    dlg.showModal();
  });
  dlg.querySelector("[data-lb-prev]").addEventListener("click", () => show(index - 1));
  dlg.querySelector("[data-lb-next]").addEventListener("click", () => show(index + 1));
  dlg.querySelector("[data-lb-close]").addEventListener("click", () => dlg.close());
  dlg.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") show(index - 1);
    if (e.key === "ArrowRight") show(index + 1);
  });
  dlg.addEventListener("close", () => { if (lastFocus) lastFocus.focus(); });
  let x0 = null;
  dlg.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  dlg.addEventListener("touchend", (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
    x0 = null;
  });
})();
