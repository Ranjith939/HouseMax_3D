"""Content Security Policy with a per-request nonce (exposed as request.csp_nonce)."""

import secrets

# The Blueprint3D planner under /bp3d/ is a legacy static app with inline scripts; it gets
# no CSP header and may be framed by our own pages.
EXEMPT_PREFIXES = ("/bp3d/",)

POLICY = {
    "default-src": ["'self'"],
    "script-src": ["'self'", "https://js.stripe.com", "https://www.googletagmanager.com"],
    "style-src": ["'self'", "'unsafe-inline'"],
    "img-src": ["'self'", "data:", "blob:", "https://images.unsplash.com", "https://*.google-analytics.com",
                "https://*.googletagmanager.com"],
    "font-src": ["'self'", "data:"],
    "connect-src": ["'self'", "https://api.stripe.com", "https://*.google-analytics.com",
                    "https://*.analytics.google.com", "https://*.googletagmanager.com"],
    "frame-src": ["'self'", "https://js.stripe.com", "https://hooks.stripe.com"],
    "frame-ancestors": ["'none'"],
    "form-action": ["'self'"],
    "base-uri": ["'self'"],
    "object-src": ["'none'"],
}


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        response = self.get_response(request)
        if request.path.startswith(EXEMPT_PREFIXES):
            response.headers.pop("X-Frame-Options", None)
            return response
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(self \"https://js.stripe.com\")")
        if "Content-Security-Policy" not in response.headers:
            directives = dict(POLICY)
            directives["script-src"] = [*POLICY["script-src"], f"'nonce-{request.csp_nonce}'"]
            response.headers["Content-Security-Policy"] = "; ".join(
                f"{name} {' '.join(values)}" for name, values in directives.items()
            )
        return response
