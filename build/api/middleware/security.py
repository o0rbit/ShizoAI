"""
Input Validation & Security Middleware
========================================
Validates all incoming requests BEFORE the handler (Header-only).
Body validation happens in the Pydantic Models.

Phase 8B (2026-07-06) — adds security headers to every response:
- Content-Security-Policy (relaxed for /api/auth/oidc/callback because Authentik
  does a top-level redirect and we need to allow framing during the roundtrip)
- Strict-Transport-Security (HSTS, 1 year, includeSubDomains)
- X-Frame-Options (DENY by default, SAMEORIGIN for /api/auth/oidc/*)
- X-Content-Type-Options: nosniff (always)
- Referrer-Policy: strict-origin-when-cross-origin
- Permissions-Policy: disable unused browser features (camera, mic, geolocation)
- Cross-Origin-Opener-Policy: same-origin
- Cross-Origin-Resource-Policy: same-origin

Inputs validated:
- Header count + per-header size
- Content-Type for POST/PUT/PATCH
- Suspicious SQL/path-traversal patterns in query params
- Request body size via Content-Length
"""
import logging
import re
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.datastructures import Headers

logger = logging.getLogger("shizoai_gateway")

MAX_HEADER_SIZE = 8192
MAX_TOTAL_HEADERS = 64
MAX_BODY_SIZE = 1024 * 1024  # 1 MB

SUSPICIOUS_PATTERNS = [
    r"(\bUNION\b|\bSELECT\b|\bINSERT\b|\bUPDATE\b|\bDELETE\b|\bDROP\b)",
    r"(--|#|/\*|\*/)",
    r"(\bOR\b\s+['\d\w]+=['\d\w]+|\bAND\b\s+['\d\w]+=['\d\w]+)",  # '1'='1', 1=1, 'a'='a'
    r"(\.\./|\.\.\\|%2e%2e)",
    r"(\bEXEC\b|\bEXECUTE\b|\bxp_)",
    r"(<script|javascript:|on\w+\s*=)",  # XSS attempts in query params
]


# ─── CSP Policies ─────────────────────────────────────────────────────────
# Static Next.js export uses hashed filenames + inline JSON bootstrap,
# so 'unsafe-inline' is necessary. This is acceptable because we control
# the build artifact and no third-party scripts can inject into our pages.
#
# Reference: https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP
# o0rb-addon-authoring skill: standalone-ui-pages-pattern (Phase 17, Pitfall 3)

CSP_DEFAULT = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data: https://fonts.gstatic.com; "
    "connect-src 'self'; "
    "frame-ancestors 'self'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

# Auth callback path: Authentik does a form-post redirect with code+state.
# We relax frame-ancestors for that specific path because some IdPs open
# in an iframe during the round-trip. In practice this is fine because
# the callback returns a 302 to /api/auth/me (top-level nav).
CSP_AUTH_CALLBACK = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "frame-ancestors 'self' https://*.authentik.com https://*.o0rb.it; "
    "base-uri 'self'; "
    "form-action 'self' https://*.authentik.com https://*.o0rb.it"
)


class RequestValidationError(Exception):
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


def validate_headers(headers: Headers) -> None:
    if len(headers) > MAX_TOTAL_HEADERS:
        raise RequestValidationError(f"Too many headers: {len(headers)}", field="headers")
    for name, value in headers.items():
        if len(value.encode("utf-8")) > MAX_HEADER_SIZE:
            raise RequestValidationError(f"Header '{name}' too large", field=f"header:{name}")


def check_suspicious_value(value: str) -> bool:
    """Returns True if value matches any suspicious pattern."""
    if not isinstance(value, str):
        return False
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, value, re.IGNORECASE):
            return True
    return False


def _build_security_headers(request_path: str) -> dict[str, str]:
    """Build the security-header dict for the given request path.

    Per-path overrides:
    - /api/auth/oidc/* → relaxed CSP (allow Authentik in form-action / frame-ancestors)
    - All others → strict CSP (frame-ancestors 'self')
    """
    is_auth_path = request_path.startswith("/api/auth/oidc/")
    headers = {
        # ── Always set ──
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cross-Origin-Resource-Policy": "same-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=(), magnetometer=(), gyroscope=()",
        # ── Per-path ──
        "Content-Security-Policy": CSP_AUTH_CALLBACK if is_auth_path else CSP_DEFAULT,
        "X-Frame-Options": "SAMEORIGIN" if is_auth_path else "DENY",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    }
    return headers


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", "unknown")

        try:
            # ── 1. Header Validation ──
            validate_headers(request.headers)

            # ── 2. Content-Type Check (POST/PUT/PATCH) ──
            if request.method in ("POST", "PUT", "PATCH"):
                content_type = request.headers.get("content-type", "")
                valid_types = ["application/json", "multipart/form-data", "application/x-www-form-urlencoded"]
                if content_type and not any(ct in content_type for ct in valid_types):
                    logger.warning(f"⚠️ [{request_id}] Unsupported Content-Type: {content_type}")
                    return JSONResponse(status_code=415, content={"error": "Unsupported Media Type"})

            # ── 3. Suspicious Pattern Check (only query params as strings) ──
            for key, value in request.query_params.items():
                if check_suspicious_value(key) or check_suspicious_value(str(value)):
                    logger.warning(f"⚠️ [{request_id}] Suspicious patterns in query params")
                    return JSONResponse(status_code=400, content={"error": "Bad Request", "detail": "Suspicious input detected"})

            # ── 4. Body Size Check (via Content-Length Header) ──
            content_length = request.headers.get("content-length")
            if content_length:
                try:
                    if int(content_length) > MAX_BODY_SIZE:
                        logger.warning(f"⚠️ [{request_id}] Body too large: {content_length} bytes")
                        return JSONResponse(status_code=400, content={"error": "Bad Request", "detail": "Request body too large"})
                except ValueError:
                    pass

            # ── 5. Handler runs ──
            response = await call_next(request)

            # ── 6. Inject security headers ──
            for header_name, header_value in _build_security_headers(request.url.path).items():
                response.headers[header_name] = header_value

            return response

        except RequestValidationError as e:
            logger.warning(f"⚠️ [{request_id}] Validation failed: {e.message}")
            return JSONResponse(status_code=400, content={"error": "Bad Request", "detail": e.message})
        except Exception as e:
            logger.error(f"❌ [{request_id}] Security middleware error: {e}")
            return JSONResponse(status_code=500, content={"error": "Internal Server Error", "detail": "Security check failed"})


def setup_security_middleware(app):
    app.add_middleware(SecurityMiddleware)
    logger.info("🔒 Security Middleware aktiviert (CSP + HSTS + nosniff + Permissions-Policy)")