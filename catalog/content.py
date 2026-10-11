"""Materials library seed data. Colours and roughness mirror the 3D scene's VARIANTS (static/js/three/room.js)."""

FINISHES = [
    # Wood
    dict(slug="light-oak", name="Light oak", category="wood", pattern="wood", base_color="#d9bc93", roughness="0.55",
         description="Pale, straight-grained European oak with a matt oiled finish. Brightens north-facing rooms.",
         best_for="Wall panelling, joinery, dining tables", care="Re-oil yearly; wipe with a damp cloth.",
         scene_category="wood", scene_key="oak", shop_query="wood", sort_order=1),
    dict(slug="dark-walnut", name="Dark walnut", category="wood", pattern="wood", base_color="#6a4630", roughness="0.45",
         description="Rich chocolate walnut with a soft sheen; reads warm and tailored under evening light.",
         best_for="Media consoles, accent furniture, libraries", care="Keep out of strong direct sun to limit fading.",
         scene_category="wood", scene_key="walnut", shop_query="walnut", sort_order=2),
    dict(slug="smoked-ash", name="Smoked ash", category="wood", pattern="wood", base_color="#9c8a78", roughness="0.6",
         description="Ash fumed to a grey-brown, keeping a pronounced open grain.",
         best_for="Contemporary joinery, stair treads", care="Hard-wax oil; avoid standing water.",
         scene_category="wood", scene_key="ash", sort_order=3),
    # Stone & flooring
    dict(slug="white-marble", name="White marble", category="stone", pattern="marble", base_color="#f3efe9", roughness="0.12",
         description="Polished white marble with soft grey veining. Reflects light deep into a room.",
         best_for="Living floors, coffee tables, bathroom vanities", care="Seal twice a year; wipe spills quickly.",
         scene_category="stone", scene_key="marble", shop_query="marble", sort_order=1),
    dict(slug="warm-travertine", name="Warm travertine", category="stone", pattern="marble", base_color="#d6bfa0", roughness="0.42",
         description="Honed travertine in honey tones, with a gentle natural texture underfoot.",
         best_for="Floors, bathroom walls, outdoor-indoor thresholds", care="Use pH-neutral cleaners.",
         scene_category="stone", scene_key="travertine", sort_order=2),
    dict(slug="graphite-stone", name="Graphite stone", category="flooring", pattern="concrete", base_color="#7d7a76", roughness="0.3",
         description="Dark, fine-grained stone with a satin finish for a grounded, gallery-like floor.",
         best_for="Open-plan floors, kitchens", care="Sweep regularly; mop with mild soap.",
         scene_category="stone", scene_key="graphite", sort_order=3),
    dict(slug="oak-planks", name="Wide oak planks", category="flooring", pattern="planks", base_color="#cfae84", roughness="0.5",
         description="Engineered oak boards, 22 cm wide, brushed and matt lacquered.",
         best_for="Bedrooms, living rooms", care="Felt pads under furniture; damp mop only.", sort_order=4),
    dict(slug="terrazzo", name="Ivory terrazzo", category="flooring", pattern="terrazzo", base_color="#ebe4da", roughness="0.3",
         description="Ivory terrazzo with marble chips, poured and ground in place.",
         best_for="Kitchens, hallways, bathrooms", care="Seal annually.", sort_order=5),
    # Walls
    dict(slug="ivory-plaster", name="Warm ivory plaster", category="wall", pattern="plaster", base_color="#efe7dc", roughness="0.92",
         description="Hand-trowelled mineral plaster with a soft cloudy movement.",
         best_for="Living rooms, bedrooms", care="Breathable; touch up with the same plaster.",
         scene_category="walls", scene_key="ivory", sort_order=1),
    dict(slug="greige-limewash", name="Greige limewash", category="wall", pattern="plaster", base_color="#d6cdc1", roughness="0.9",
         description="Limewash in a balanced grey-beige that pairs with both oak and walnut.",
         best_for="Feature walls, hallways", care="Recoat every few years.",
         scene_category="walls", scene_key="greige", sort_order=2),
    dict(slug="soft-clay", name="Soft clay", category="wall", pattern="plaster", base_color="#d9b9a3", roughness="0.9",
         description="Earthy clay plaster that brings warmth to large, bright rooms.",
         best_for="Dining rooms, bedrooms", care="Avoid wet areas.",
         scene_category="walls", scene_key="clay", sort_order=3),
    dict(slug="fair-concrete", name="Fair-faced concrete", category="wall", pattern="concrete", base_color="#b9b4ad", roughness="0.85",
         description="Smooth cast concrete with natural pinholes for an architectural, industrial edge.",
         best_for="Feature walls, staircases", care="Seal against stains.", sort_order=4),
    # Fabrics
    dict(slug="natural-linen", name="Natural linen", category="fabric", pattern="fabric", base_color="#ddd4c6", roughness="0.95",
         description="Stonewashed linen with a relaxed slub; softens with use.",
         best_for="Sofas, curtains, cushions", care="Removable covers; cool wash.",
         scene_category="fabric", scene_key="linen", shop_query="sofa", sort_order=1),
    dict(slug="charcoal-wool", name="Charcoal wool", category="fabric", pattern="fabric", base_color="#4b4947", roughness="0.95",
         description="Dense woven wool in deep charcoal; hard-wearing and naturally stain-resistant.",
         best_for="Family sofas, dining chairs", care="Vacuum weekly; professional clean.",
         scene_category="fabric", scene_key="charcoal", sort_order=2),
    dict(slug="sage-boucle", name="Sage bouclé", category="fabric", pattern="fabric", base_color="#9aa68f", roughness="0.95",
         description="Looped bouclé in muted sage, soft to the touch with lots of texture.",
         best_for="Lounge chairs, accent sofas", care="Spot clean.",
         scene_category="fabric", scene_key="sage", sort_order=3),
    dict(slug="terracotta-velvet", name="Terracotta velvet", category="fabric", pattern="fabric", base_color="#b5654a", roughness="0.8",
         description="Cotton velvet in burnt terracotta, picking up the HOUSEMAX accent colour.",
         best_for="Statement chairs, cushions", care="Brush with the pile; spot clean.",
         scene_category="fabric", scene_key="terracotta", sort_order=4),
    # Metals
    dict(slug="brushed-brass", name="Brushed brass", category="metal", pattern="solid", base_color="#c49a5a", roughness="0.28",
         metalness="1.0", description="Warm brushed brass that develops a gentle patina over time.",
         best_for="Lighting, handles, side tables", care="Dry cloth; avoid abrasives.", shop_query="lamp", sort_order=1),
    dict(slug="blackened-steel", name="Blackened steel", category="metal", pattern="solid", base_color="#1f1d1b", roughness="0.35",
         metalness="0.85", description="Hot-blackened steel with a lacquered satin finish.",
         best_for="Window frames, table bases, stair stringers", care="Wipe dry.", sort_order=2),
]


def seed_finishes():
    from .models import MaterialFinish

    for row in FINISHES:
        MaterialFinish.objects.update_or_create(slug=row["slug"], defaults={k: v for k, v in row.items() if k != "slug"})
    return len(FINISHES)
