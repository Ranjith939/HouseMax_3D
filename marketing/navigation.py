"""Site navigation: one definition used by the header (desktop + mobile) and the footer."""

NAV_GROUPS = [
    {"label": "Inspiration", "prefixes": ["/gallery", "/projects"], "items": [
        {"href": "/gallery", "label": "Design gallery", "hint": "Rooms and styles to explore"},
        {"href": "/projects", "label": "Projects", "hint": "Concept projects in depth"},
    ]},
    {"label": "Design", "prefixes": ["/studio", "/explore-3d", "/planner"], "items": [
        {"href": "/studio", "label": "AI Design Studio", "hint": "Restyle a photo of your room"},
        {"href": "/explore-3d", "label": "3D Explorer", "hint": "Walk through a room and try finishes"},
        {"href": "/planner", "label": "3D Planner", "hint": "Draw your floor plan and furnish it"},
    ]},
    {"label": "Shop", "prefixes": ["/shop", "/materials", "/search"], "items": [
        {"href": "/shop", "label": "Furniture & decor", "hint": "The full catalogue"},
        {"href": "/materials", "label": "Materials library", "hint": "Woods, stones, fabrics, finishes"},
        {"href": "/search", "label": "Smart search", "hint": "Search with recommendations"},
    ]},
]

NAV_LINKS = [{"href": "/about", "label": "About"}, {"href": "/contact", "label": "Contact"}]
