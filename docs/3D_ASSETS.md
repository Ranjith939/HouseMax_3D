# HOUSEMAX 3D scenes and assets

All 3D content is original and procedural: every room is modelled in code with Three.js (no premade models,
scans or stock textures). Textures are generated at runtime on `<canvas>`, so the live scenes download about
1 MB of JavaScript and no image files.

## Files

| File | Purpose |
|---|---|
| `static/js/three/textures.js` | Seeded, tileable procedural PBR maps: marble, wood planks, wood grain, fabric weave, plaster, concrete, terrazzo, UI panels. Colour maps are luminance-only so finishes change through the material's real `color`/`roughness` |
| `static/js/three/room.js` | The signature living room (`createRoom`), material variants (`VARIANTS`) and the modelling kit |
| `static/js/three/rooms.js` | Bedroom, kitchen, bathroom, home office and dining room built from the same kit |
| `static/js/three/stage.js` | Shared renderer, environment, lighting, on-demand rendering, device tiering |
| `static/js/three/story.js` | Homepage scroll story (GSAP ScrollTrigger) |
| `static/js/three/explorer.js` | Interactive explorer (`/explore-3d`) |
| `static/js/three/swatches.js` | Materials library swatches (same textures as the scenes) |
| `static/js/three/render.js` + `/dev/render` | DEBUG-only still renderer and GLB exporter |
| `static/models/housemax-living-room.glb` | Exported living room (6.4 MB, 1K embedded textures) |

## Scene hierarchy (living room)

```
ROOM_ROOT
├─ ARCHITECTURE   FLOOR (FLOOR_SLAB, FLOOR_FINISH) · WALLS · CEILING (CEILING_SLABS, FALSE_CEILING, COVE_GLOW)
│                 WINDOWS (WINDOW_GLASS, WINDOW_FRAMES) · DOORS · WALL_PANELS · STAIRCASE
├─ FURNITURE      SOFA (SOFA_MAIN, SOFA_RETURN, SCATTER_CUSHIONS) · LOUNGE_CHAIR · COFFEE_TABLE · SIDE_TABLE
│                 TV_CONSOLE (TELEVISION) · DINING_TABLE · DINING_CHAIRS (DINING_CHAIR_0…5)
├─ LIGHTING       CEILING_LIGHTS (DOWNLIGHT_n, DINING_PENDANTS) · FLOOR_LAMP · ACCENT_LIGHTS
├─ DECORATION     PLANTS · BOOKS · VASES · DECORATIVE_OBJECTS · CURTAINS · RUG
├─ AI_ELEMENTS    BLUEPRINT (BLUEPRINT_GRID, BLUEPRINT_OUTLINES) · AI_HIGHLIGHT
├─ MATERIAL_ELEMENTS  MATERIAL_CARD_0…5 (floating finish cards)
├─ UI_ELEMENTS    UI_PANEL_LAYOUT · UI_PANEL_STYLE · UI_PANEL_LIGHT (no baked text; the page overlays HTML)
├─ MATERIAL_VARIANTS  data only (userData.variants)
├─ INTERACTION_POINTS POINT_SOFA, POINT_COFFEE_TABLE, POINT_FEATURE_WALL, POINT_FLOOR, POINT_DINING, …
└─ CAMERA_TARGETS     CAM_<NAME> / CAM_<NAME>_TARGET for OUTSIDE, ENTRY, LIVING, DETAIL, DINING, WINDOW, OVERVIEW
```

The groups from the homepage brief map as: ROOM_ARCHITECTURE → ARCHITECTURE; FLOOR, CEILING, WINDOWS, DOORS as
named; SOFA; CHAIRS → LOUNGE_CHAIR + DINING_CHAIRS; TABLES → COFFEE_TABLE, SIDE_TABLE, DINING_TABLE; TV_UNIT →
TV_CONSOLE; DINING → DINING_TABLE + DINING_CHAIRS + DINING_PENDANTS; LIGHTING; PLANTS; DECORATION; AI_ELEMENTS;
MATERIAL_ELEMENTS; UI_ELEMENTS.

Furniture origins sit at their floor contact point, so pieces can be lifted, floated or swapped
independently. Units are metres; the room is 11 × 7.5 m with a 3.1 m ceiling and an open front for camera moves.

## Materials and variants

`VARIANTS` in `room.js` (mirrored by the `MaterialFinish` library) defines real property sets:

* **Wood:** light oak, dark walnut, smoked ash
* **Floor stone:** white marble, warm travertine, graphite stone
* **Upholstery:** natural linen, charcoal wool, sage bouclé, terracotta velvet
* **Walls:** warm ivory, greige, soft clay
* **Lighting:** warm 2700K, neutral 3500K, cool 4500K

Timber, upholstery and stone use object-space box UVs so texel density follows real size.

## Scroll story (homepage)

One GSAP timeline, scrubbed by one ScrollTrigger, tweens a single `progress` value (0–6). `applyState()`
derives everything from it: camera position/target (Catmull-Rom path), wall panels, glazing, floor finish,
staircase, furniture entrance order, material blends (A: oak/marble/linen/warm → B: walnut/travertine/charcoal/cool
→ C: walnut/travertine/linen/warm), blueprint opacity, AI panels and cards, HTML labels and scene copy.
Because the scene is a pure function of scroll position it stays correct when scrolling fast, backwards,
after refresh or resize. It only starts on desktop-class devices with WebGL 2 and no reduced-motion
preference, and it loads lazily when the section approaches the viewport. Everyone else sees the same
six scenes as pre-rendered stills with the same copy.

| Scene | Progress | What changes |
|---|---|---|
| 1 Shell | 0–1 | Camera approaches; bare slab and walls; blueprint grid and furniture outlines |
| 2 Structure | 1–2 | Panels rise, glazing frames appear, stone floor rolls out, lights and stair emerge |
| 3 Furniture | 2–3 | Pieces settle in sequence with a short drop and turn |
| 4 Materials | 3–4 | Real material blends A → B → C |
| 5 AI | 4–5 | Panels, swatch cards, highlight box, labels; furniture floats and separates slightly |
| 6 Reveal | 5–6 | Interface steps aside, evening lighting, camera pulls back; "Start Your Design" CTA |

## Regenerating assets

With the dev server running (`DEBUG=True`) and Playwright installed (`CHROMIUM_PATH` may point at a system
Chromium):

```bash
python scripts/render_story_stills.py      # static/img/story/scene-1..6.webp
python scripts/render_gallery.py           # static/img/renders/*.webp from inspiration/content.py
python scripts/export_room_glb.py          # static/models/housemax-living-room.glb
```

Gallery/project imagery is defined next to its content in `inspiration/content.py` (each image carries the
render recipe that produced it).
