"""Export the HOUSEMAX signature living room (procedural Three.js scene) to GLB.

Usage (dev server running with DEBUG=True):  python scripts/export_room_glb.py [base_url] [room]
Writes static/models/housemax-<room>.glb with the full named hierarchy (ROOM_ROOT > ARCHITECTURE,
FURNITURE, LIGHTING, DECORATION, AI_ELEMENTS, MATERIAL_ELEMENTS, UI_ELEMENTS, INTERACTION_POINTS,
CAMERA_TARGETS) and embedded 1K textures, for use in Blender, R3F or other tools.
"""

import base64
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ROOM = sys.argv[2] if len(sys.argv) > 2 else "living"
OUT = Path(__file__).resolve().parent.parent / "static" / "models"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=ARGS, executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page(viewport={"width": 800, "height": 500})
        page.goto(f"{BASE}/dev/render?room={ROOM}")
        page.wait_for_function("window.__render && window.__render.done", timeout=180000)
        data = base64.b64decode(page.evaluate("window.__render.exportGLB()"))
        target = OUT / f"housemax-{'living-room' if ROOM == 'living' else ROOM}.glb"
        target.write_bytes(data)
        print("wrote", target, f"{len(data) / 1e6:.1f} MB")
        browser.close()


if __name__ == "__main__":
    main()
