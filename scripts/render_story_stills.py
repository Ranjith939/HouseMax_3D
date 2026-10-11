"""Render the homepage story fallback stills from the live 3D scene.

Usage (with the dev server running):  python scripts/render_story_stills.py [base_url]
Writes static/img/story/scene-1..6.webp. Needs Playwright + Chromium (set CHROMIUM_PATH to use a
system Chromium); uses SwiftShader when no GPU is available.
"""

import base64
import io
import os
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent.parent / "static" / "img" / "story"
PROGRESS = [0.55, 1.8, 2.8, 3.45, 4.7, 6.0]
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=ARGS, executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        page.goto(f"{BASE}/?story-capture=1")
        page.locator("[data-story]").scroll_into_view_if_needed()
        page.wait_for_function("window.__story !== undefined", timeout=180000)
        for i, prog in enumerate(PROGRESS, start=1):
            data_url = page.evaluate(
                "(p) => { window.__story.setProgress(p);"
                " return window.__story.stage.renderer.domElement.toDataURL('image/png'); }",
                prog,
            )
            img = Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB")
            img.save(OUT / f"scene-{i}.webp", "WEBP", quality=82, method=6)
            print("wrote", OUT / f"scene-{i}.webp", img.size)
        browser.close()


if __name__ == "__main__":
    main()
