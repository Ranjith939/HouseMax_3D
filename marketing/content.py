"""Static page content extracted from Home.tsx."""

FEATURES = [
    {"icon": "palette", "title": "Interior Design", "action": "consultation",
     "description": "Expert design consultation and personalized style recommendations"},
    {"icon": "layers", "title": "3D Planning", "href": "/planner",
     "description": "Visualize your space in 3D before making any changes"},
    {"icon": "shopping-bag", "title": "Premium Products", "href": "/shop",
     "description": "Curated collection of high-quality interior furnishings"},
    {"icon": "sparkles", "title": "AI Assistant", "action": "assistant",
     "description": "Get instant design advice powered by artificial intelligence"},
]

SERVICES = [
    {"icon": "palette", "title": "Style Consultation",
     "description": "Get personalized style recommendations based on your preferences and space requirements."},
    {"icon": "layers", "title": "Space Planning",
     "description": "Optimize your space layout for maximum functionality and visual appeal."},
    {"icon": "shopping-bag", "title": "Product Selection",
     "description": "Curated furniture and decor selections that perfectly match your design vision."},
]

AI_SYSTEM_PROMPT = (
    "You are a helpful interior design assistant for HOUSEMAX, an Indian interior design and furniture store "
    "with a 3D room planner. You help users with design ideas, color schemes, furniture recommendations, space "
    "planning tips, and product suggestions. Prices are in Indian rupees. Be friendly, concise, and provide "
    "actionable advice."
)

AI_WELCOME = (
    "Hi! I'm your HOUSEMAX design assistant. Ask me about colour schemes, layouts or furniture, "
    "or say \"recommend a sofa\" to see products."
)

AI_FALLBACK = (
    "I can help with colour palettes, layouts and furniture picks. Try asking for product recommendations, "
    "or open the 3D planner to sketch your room."
)
