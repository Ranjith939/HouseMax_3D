"""Concept projects for the Projects portfolio and the Design Gallery.

These are HOUSEMAX concept designs, not client builds: every image is rendered from the original 3D rooms
in static/js/three (see scripts/render_gallery.py), and pages label them "Concept project".
Each image carries the render recipe that produced it, so content and imagery cannot drift apart.
"""

W, S, F, WL = "wood", "stone", "fabric", "walls"


def img(name, room, title, alt, *, render, caption="", mood="", materials="", hero=False, featured=False,
        before_of=None, order=0):
    return dict(name=name, room=room, title=title, alt=alt, render=render, caption=caption, mood=mood,
                materials=materials, hero=hero, featured=featured, before_of=before_of, order=order)


PROJECTS = [
    dict(
        slug="walnut-residence", title="The Walnut Residence", kind="apartment", style="warm-minimal", area_sqm=210,
        featured=True, order=1,
        summary="A sea-facing apartment wrapped in fluted walnut, honed travertine and soft linen.",
        brief="Make a long, bright living space feel intimate in the evening without losing the daylight.",
        description=(
            "The plan opens one continuous room from the window wall to the dining table, then tempers it with "
            "material: a fluted walnut wall absorbs the media zone, travertine runs uninterrupted underfoot, and "
            "a lowered perimeter ceiling hides a warm cove that takes over when the sun goes down.\n\n"
            "Furniture stays low so the view leads. The L-shaped sofa anchors the room, the lounge chair turns "
            "toward the glazing, and twin brass pendants mark the dining table."
        ),
        palette=[["Dark walnut", "#6a4630"], ["Warm travertine", "#d6bfa0"], ["Natural linen", "#ddd4c6"],
                 ["Brushed brass", "#c49a5a"], ["Warm ivory", "#efe7dc"]],
        features=["Fluted walnut media wall with shadow gaps", "Travertine laid through living and dining",
                  "Perimeter cove lighting at 2700K", "Floating timber stair to the upper floor"],
        finishes=["dark-walnut", "warm-travertine", "natural-linen", "brushed-brass", "ivory-plaster"],
        images=[
            img("walnut-living-evening", "living", "Living room at dusk",
                "Living room at dusk: linen L-shaped sofa facing a fluted walnut media wall, travertine floor and warm cove lighting",
                render={"room": "living", "cam": "living", W: "walnut", S: "travertine", "mood": "evening"},
                mood="Evening, warm 2700K light", materials="Walnut, travertine, linen", hero=True, featured=True, order=1),
            img("walnut-living-overview", "living", "The whole floor",
                "Cutaway overview of the open-plan living and dining room with a floating stair",
                render={"room": "living", "cam": "overview", W: "walnut", S: "travertine"},
                mood="Daylight", materials="Walnut, travertine", order=2),
            img("walnut-living-shell", "living", "Before: the architectural shell",
                "The same living room as an empty shell before finishes and furniture",
                render={"room": "living", "cam": "overview", "empty": "1", W: "walnut", S: "travertine"},
                mood="Unfinished shell", before_of="walnut-living-overview", order=3),
            img("walnut-dining", "dining", "Dining room",
                "Six-seat walnut dining table under a linear brass chandelier, walnut-panelled wall behind",
                render={"room": "dining", "cam": "main", W: "walnut", S: "travertine", WL: "greige"},
                mood="Daylight", materials="Walnut panelling, travertine", featured=True, order=4),
            img("walnut-bedroom", "bedroom", "Main bedroom",
                "Bedroom with an upholstered headboard wall, walnut nightstands and a leather bench",
                render={"room": "bedroom", "cam": "main", W: "walnut", WL: "greige"},
                mood="Morning light", materials="Walnut, linen, greige limewash", order=5),
        ],
    ),
    dict(
        slug="courtyard-villa", title="Courtyard Villa", kind="villa", style="contemporary", area_sqm=340,
        featured=True, order=2,
        summary="A contemporary villa in light oak and white marble, organised around daylight.",
        brief="A family villa where every main room opens to glazing, with materials that stay calm and bright.",
        description=(
            "Light oak and polished white marble keep the palette quiet so the courtyard light can do the work. "
            "Floor-to-ceiling steel-framed glazing lines one side of each room.\n\n"
            "The kitchen is planned around a waterfall-edge marble island; the bathroom pairs a freestanding tub "
            "with a walk-in shower; the study is a library wall with a desk turned to the window."
        ),
        palette=[["Light oak", "#d9bc93"], ["White marble", "#f3efe9"], ["Natural linen", "#ddd4c6"],
                 ["Blackened steel", "#1f1d1b"]],
        features=["Steel-framed floor-to-ceiling glazing", "Waterfall-edge marble kitchen island",
                  "Freestanding bath beside the window wall", "Full-height library wall in the study"],
        finishes=["light-oak", "white-marble", "natural-linen", "blackened-steel"],
        images=[
            img("villa-living", "living", "Living room",
                "Bright living room with a linen sofa, light oak fluted wall and white marble floor",
                render={"room": "living", "cam": "living", W: "oak", S: "marble"},
                mood="Midday", materials="Oak, marble, linen", hero=True, featured=True, order=1),
            img("villa-kitchen", "kitchen", "Kitchen and island",
                "Kitchen with a waterfall marble island, three leather stools and brass pendants",
                render={"room": "kitchen", "cam": "main", W: "oak", S: "marble"},
                mood="Daylight", materials="Oak joinery, marble", featured=True, order=2),
            img("villa-kitchen-shell", "kitchen", "Before: the empty kitchen",
                "The kitchen as an empty shell before joinery and furniture",
                render={"room": "kitchen", "cam": "main", "empty": "1"},
                mood="Unfinished shell", before_of="villa-kitchen", order=3),
            img("villa-bathroom", "bathroom", "Main bathroom",
                "Marble bathroom with a freestanding tub by the window and a double vanity",
                render={"room": "bathroom", "cam": "main", W: "oak", S: "marble"},
                mood="Daylight", materials="Marble, oak, brass", order=4),
            img("villa-office", "office", "Study",
                "Study with a full-height oak library wall, desk and leather lounge chair",
                render={"room": "office", "cam": "main", W: "oak", S: "marble"},
                mood="Afternoon", materials="Oak, marble", order=5),
        ],
    ),
    dict(
        slug="graphite-loft", title="Graphite Loft", kind="apartment", style="industrial", area_sqm=160,
        order=3,
        summary="Smoked ash, graphite stone and charcoal wool under cool, gallery-like light.",
        brief="A city loft that feels tailored rather than raw, with a workspace that can disappear after hours.",
        description=(
            "Graphite stone floors and smoked ash joinery give the loft a deliberately darker base. Charcoal wool "
            "upholstery and cool 4500K lighting keep it crisp.\n\n"
            "The study sits within the main volume; a full library wall makes it read as furniture, not an office."
        ),
        palette=[["Smoked ash", "#9c8a78"], ["Graphite stone", "#7d7a76"], ["Charcoal wool", "#4b4947"],
                 ["Greige", "#d6cdc1"]],
        features=["Graphite stone throughout", "Smoked ash joinery", "Cool 4500K lighting scheme"],
        finishes=["smoked-ash", "graphite-stone", "charcoal-wool", "greige-limewash"],
        images=[
            img("loft-living", "living", "Living room",
                "Loft living room with a charcoal sofa, smoked ash wall panelling and graphite floor",
                render={"room": "living", "cam": "living", W: "ash", S: "graphite", F: "charcoal", WL: "greige", "light": "cool"},
                mood="Cool daylight", materials="Ash, graphite, wool", hero=True, featured=True, order=1),
            img("loft-office", "office", "Library and desk",
                "Workspace in front of a smoked ash library wall on a graphite stone floor",
                render={"room": "office", "cam": "wide", W: "ash", S: "graphite", F: "charcoal", WL: "greige"},
                mood="Overcast", materials="Ash, graphite", order=2),
            img("loft-kitchen", "kitchen", "Kitchen from the dining nook",
                "Walnut kitchen with graphite floor seen from the dining nook",
                render={"room": "kitchen", "cam": "detail", W: "walnut", S: "graphite", WL: "greige"},
                mood="Evening", materials="Walnut, graphite", order=3),
        ],
    ),
    dict(
        slug="sage-house", title="Sage House", kind="house", style="japandi", area_sqm=260,
        featured=True, order=4,
        summary="A Japandi family home in oak, sage bouclé and soft clay plaster.",
        brief="A calm, low-maintenance home for a young family, warm enough for long evenings in.",
        description=(
            "Oak joinery and clay-toned plaster set a soft, natural base. Sage bouclé upholstery adds colour "
            "without pattern, and travertine in the bathroom keeps the palette earthy.\n\n"
            "Rooms are furnished sparingly, with storage built into walls so surfaces stay clear."
        ),
        palette=[["Light oak", "#d9bc93"], ["Sage bouclé", "#9aa68f"], ["Soft clay", "#d9b9a3"],
                 ["Warm travertine", "#d6bfa0"]],
        features=["Fluted oak wardrobe wall", "Clay plaster throughout", "Travertine bathroom"],
        finishes=["light-oak", "sage-boucle", "soft-clay", "warm-travertine"],
        images=[
            img("sage-bedroom", "bedroom", "Bedroom",
                "Bedroom with sage upholstered headboard panels, oak floor and a fluted oak wardrobe",
                render={"room": "bedroom", "cam": "wide", W: "oak", F: "sage", WL: "clay"},
                mood="Morning light", materials="Oak, sage bouclé, clay", hero=True, featured=True, order=1),
            img("sage-living", "living", "Living room detail",
                "Close view of a sage sofa and marble coffee table against an oak wall",
                render={"room": "living", "cam": "detail", W: "oak", S: "travertine", F: "sage", WL: "clay"},
                mood="Soft daylight", materials="Sage bouclé, oak, travertine", order=2),
            img("sage-dining", "dining", "Dining room",
                "Oak dining table and chairs in a clay-plastered room with an oak-panelled wall",
                render={"room": "dining", "cam": "wide", W: "oak", S: "travertine", F: "sage", WL: "clay"},
                mood="Daylight", materials="Oak, clay plaster", order=3),
            img("sage-bathroom", "bathroom", "Bathroom",
                "Travertine bathroom with a freestanding tub and oak vanity",
                render={"room": "bathroom", "cam": "wide", W: "oak", S: "travertine"},
                mood="Daylight", materials="Travertine, oak", order=4),
        ],
    ),
    dict(
        slug="terracotta-studio", title="Terracotta Studio", kind="studio", style="contemporary", area_sqm=58,
        order=5,
        summary="A compact studio apartment warmed by terracotta velvet and clay walls.",
        brief="Fit living, sleeping and working into 58 m² without it feeling like one room doing three jobs.",
        description=(
            "A single accent colour, terracotta, ties the zones together while smoked ash and travertine keep the "
            "background quiet. Each zone has its own light so the room can change role through the day."
        ),
        palette=[["Terracotta velvet", "#b5654a"], ["Smoked ash", "#9c8a78"], ["Warm travertine", "#d6bfa0"],
                 ["Soft clay", "#d9b9a3"]],
        features=["One accent colour across zones", "Zoned lighting for day and evening"],
        finishes=["terracotta-velvet", "smoked-ash", "warm-travertine", "soft-clay"],
        images=[
            img("studio-living", "living", "Living zone",
                "Living zone with a terracotta velvet sofa, smoked ash wall and travertine floor",
                render={"room": "living", "cam": "living", W: "ash", S: "travertine", F: "terracotta", WL: "clay"},
                mood="Afternoon", materials="Terracotta velvet, ash", hero=True, featured=True, order=1),
            img("studio-bedroom", "bedroom", "Sleeping zone",
                "Bed with terracotta headboard panels and ash nightstands",
                render={"room": "bedroom", "cam": "detail", W: "ash", F: "terracotta", WL: "clay"},
                mood="Evening", materials="Terracotta, ash", order=2),
            img("studio-office", "office", "Work corner",
                "Work corner with a desk by the window and a library wall",
                render={"room": "office", "cam": "detail", W: "ash", S: "travertine", F: "terracotta", WL: "clay"},
                mood="Daylight", materials="Ash, travertine", order=3),
        ],
    ),
    dict(
        slug="marble-penthouse", title="Marble Penthouse", kind="apartment", style="luxe", area_sqm=290,
        order=6,
        summary="White marble, dark walnut and charcoal wool for a penthouse made for entertaining.",
        brief="Formal enough for dinners of twelve, relaxed enough for a quiet weekend.",
        description=(
            "Polished white marble floors carry from the living room into the dining room and bathrooms. Dark "
            "walnut joinery and charcoal upholstery give the bright stone weight.\n\n"
            "In the evening the scheme switches to warm, low light: the chandelier, the arc lamp and the cove."
        ),
        palette=[["White marble", "#f3efe9"], ["Dark walnut", "#6a4630"], ["Charcoal wool", "#4b4947"],
                 ["Brushed brass", "#c49a5a"]],
        features=["Book-matched marble walls in the bathroom", "Linear brass chandelier", "Walnut panelling"],
        finishes=["white-marble", "dark-walnut", "charcoal-wool", "brushed-brass"],
        images=[
            img("penthouse-dining", "dining", "Dining room at night",
                "Dining room at night under a linear brass chandelier, walnut panelling and marble floor",
                render={"room": "dining", "cam": "main", W: "walnut", S: "marble", F: "charcoal", "mood": "evening"},
                mood="Evening", materials="Walnut, marble, brass", hero=True, featured=True, order=1),
            img("penthouse-living", "living", "Window wall",
                "Living room viewed toward the window wall with a charcoal sofa and walnut accents",
                render={"room": "living", "cam": "window", W: "walnut", S: "marble", F: "charcoal"},
                mood="Daylight", materials="Marble, walnut, wool", order=2),
            img("penthouse-bathroom", "bathroom", "Marble bathroom",
                "Marble bathroom with a walnut double vanity and walk-in shower",
                render={"room": "bathroom", "cam": "detail", W: "walnut", S: "marble"},
                mood="Daylight", materials="Marble, walnut", order=3),
            img("penthouse-bedroom", "bedroom", "Guest bedroom",
                "Bedroom with charcoal headboard panels, walnut wardrobe and oak floor",
                render={"room": "bedroom", "cam": "main", W: "walnut", F: "charcoal", WL: "greige", "mood": "evening"},
                mood="Evening", materials="Walnut, charcoal wool", order=4),
        ],
    ),
]


def seed_projects():
    from catalog.models import MaterialFinish

    from .models import Project, ProjectImage

    for data in PROJECTS:
        fields = {k: data[k] for k in ("title", "kind", "style", "summary", "description", "brief", "features", "area_sqm")}
        fields["featured"] = data.get("featured", False)
        fields["palette"] = [{"name": n, "hex": h} for n, h in data["palette"]]
        fields["sort_order"] = data["order"]
        project, _ = Project.objects.update_or_create(slug=data["slug"], defaults=fields)
        project.finishes.set(MaterialFinish.objects.filter(slug__in=data["finishes"]))
        by_name = {}
        for im in data["images"]:
            obj, _ = ProjectImage.objects.update_or_create(project=project, image=f"img/renders/{im['name']}.webp", defaults={
                "room_type": im["room"], "title": im["title"], "caption": im["caption"], "alt": im["alt"],
                "mood": im["mood"], "materials_note": im["materials"], "is_hero": im["hero"], "featured": im["featured"],
                "is_before": bool(im["before_of"]), "sort_order": im["order"],
                "scene": {k: v for k, v in im["render"].items() if k in ("wood", "stone", "fabric", "walls", "light")},
            })
            by_name[im["name"]] = obj
        for im in data["images"]:
            if im["before_of"]:
                ProjectImage.objects.filter(pk=by_name[im["name"]].pk).update(pair=by_name[im["before_of"]])
    return len(PROJECTS)
