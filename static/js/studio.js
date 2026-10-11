// Studio: upload preview + drag-and-drop, and swatch colours for material checkboxes.
(function () {
  "use strict";
  const zone = document.querySelector("[data-dropzone]");
  if (zone) {
    const input = zone.querySelector("input[type=file]");
    const img = zone.querySelector("[data-preview]");
    const placeholder = zone.querySelector("[data-placeholder]");
    const preview = (file) => {
      if (!file || !file.type.startsWith("image/")) return;
      img.src = URL.createObjectURL(file);
      img.hidden = false;
      placeholder.hidden = true;
    };
    input.addEventListener("change", () => preview(input.files[0]));
    ["dragenter", "dragover"].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); zone.classList.add("is-drag"); }));
    ["dragleave", "drop"].forEach((t) => zone.addEventListener(t, () => zone.classList.remove("is-drag")));
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      if (!e.dataTransfer.files.length) return;
      input.files = e.dataTransfer.files;
      preview(input.files[0]);
    });
  }
  const colors = document.getElementById("finish-colors");
  if (colors) {
    const map = JSON.parse(colors.textContent);
    document.querySelectorAll("[data-finish-color]").forEach((el) => { el.style.background = map[el.dataset.finishColor] || "#ccc"; });
  }
})();
