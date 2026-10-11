"""Render the original gallery / project imagery from the HOUSEMAX 3D rooms.

Usage (dev server running with DEBUG=True):
    python scripts/render_gallery.py [base_url] [only-name-substring]
Each entry in inspiration/renders.py becomes static/img/renders/<name>.webp (1600x1000).
"""

import base64
import io
import os
import sys
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from inspiration.renders import RENDERS  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
OUT = ROOT / "static" / "img" / "renders"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=ARGS, executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        for name, params in RENDERS.items():
            if ONLY and ONLY not in name:
                continue
            page.goto(f"{BASE}/dev/render?{urlencode(params)}")
            page.wait_for_function("window.__render && window.__render.done", timeout=180000)
            data_url = page.evaluate("window.__render.toDataURL()")
            img = Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB")
            img.save(OUT / f"{name}.webp", "WEBP", quality=82, method=6)
            print("wrote", name)
        browser.close()


if __name__ == "__main__":
    main()
