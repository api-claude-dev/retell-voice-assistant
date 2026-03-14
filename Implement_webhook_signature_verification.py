```python
# File: voice_ai_assistant/security/webhook_security.py

import hashlib
import hmac
import base64
import time
import logging
from collections import defaultdict
from typing import Optional, Callable
from functools import wraps

from fastapi import HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from twilio.request_validator import RequestValidator

import os

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------

def _get_twilio_auth_token() -> str:
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if not token:
        raise RuntimeError("TWILIO_AUTH_TOKEN environment variable is not set")
    return token


def _get_retell_webhook_secret() -> str:
    secret = os.getenv("RETELL_WEBHOOK_SECRET", "")
    if not secret:
        raise RuntimeError("RETELL_WEBHOOK_SECRET environment variable is not set")
    return secret


# ---------------------------------------------------------------------------
# In-memory rate limiter (swap for Redis in production)
# ---------------------------------------------------------------------------

class InMemoryRateLimiter:
    """
    Sliding-window rate limiter backed by an in-process dict.
    NOT suitable for multi-process deployments – use Redis there.
    """

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # {ip: [timestamp, ...]}
        self._store: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, identifier: str) -> bool:
        now = time.monotonic()
        window_start = now - self.window_seconds
        timestamps = self._store[identifier]

        # Evict timestamps outside the current window
        self._store[identifier] = [t for t in timestamps if t > window_start]

        if len(self._store[identifier]) >= self.max_requests:
            return False

        self._store[identifier].append(now)
        return True

    def remaining(self, identifier: str) -> int:
        now = time.monotonic()
        window_start = now - self.window_seconds
        active = [t for t in self._store[identifier] if t > window_start]
        return max(0, self.max_requests - len(active))


# Shared limiter instances (configure via env vars or constructor args)
_twilio_limiter = InMemoryRateLimiter(
    max_requests=int(os.getenv("TWILIO_RATE_LIMIT_MAX", "120")),
    window_seconds=int(os.getenv("TWILIO_RATE_LIMIT_WINDOW", "60")),
)
_retell_limiter = InMemoryRateLimiter(
    max_requests=int(os.getenv("RETELL_RATE_LIMIT_MAX", "300")),
    window_seconds=int(os.getenv("RETELL_RATE_LIMIT_WINDOW", "60")),
)
_global_limiter = InMemoryRateLimiter(
    max_requests=int(os.getenv("GLOBAL_RATE_LIMIT_MAX", "500")),
    window_seconds=int(os.getenv("GLOBAL_RATE_LIMIT_WINDOW", "60")),
)


# ---------------------------------------------------------------------------
# Twilio signature verification
# ---------------------------------------------------------------------------

async def _read_form_body(request: Request) -> dict:
    """Parse application/x-www-form-urlencoded body for Twilio requests."""
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        return dict(form)
    return {}


async def verify_twilio_signature(request: Request) -> None:
    """
    FastAPI dependency that validates the X-Twilio-Signature header.

    Raises HTTP 403 if the signature is missing or invalid.
    Raises HTTP 429 if the IP has exceeded the rate limit.
    """
    client_ip = _get_client_ip(request)

    # --- Rate limiting ---
    if not _twilio_limiter.is_allowed(client_ip):
        logger.warning("Twilio rate limit exceeded for IP %s", client_ip)
        raise HTTPException(
            status_code=429,
            detail="Too many requests – Twilio webhook rate limit exceeded",
            headers={"Retry-After": str(_twilio_limiter.window_seconds)},
        )

    # --- Signature check ---
    twilio_signature = request.headers.get("X-Twilio-Signature", "")
    if not twilio_signature:
        logger.warning("Missing X-Twilio-Signature from IP %s", client_ip)
        raise HTTPException(status_code=403, detail="Missing Twilio signature")

    # Reconstruct the full URL Twilio signed
    url = str(request.url)
    params = await _read_form_body(request)

    try:
        validator = RequestValidator(_get_twilio_auth_token())
        valid = validator.validate(url, params, twilio_signature)
    except Exception as exc:
        logger.error("Twilio signature validation error: %s", exc)
        raise HTTPException(status_code=403, detail="Signature validation error")

    if not valid:
        logger.warning(
            "Invalid Twilio signature from IP %s | URL=%s", client_ip, url
        )
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")

    logger.debug("Twilio signature verified for %s", url)


# ---------------------------------------------------------------------------
# Retell webhook secret verification
# ---------------------------------------------------------------------------

def _compute_retell_signature(secret: str, raw_body: bytes) -> str:
    """HMAC-SHA256 over the raw request body, hex-encoded."""
    return hmac.new(
        secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()


async def verify_retell_signature(request: Request) -> None:
    """
    FastAPI dependency that validates the Retell-Signature header.

    Retell signs the raw JSON body with HMAC-SHA256 using the shared secret
    and sends the hex digest in the ``Retell-Signature`` header.

    Raises HTTP 403 if the signature is missing or invalid.
    Raises HTTP 429 if the IP has exceeded the rate limit.
    """
    client_ip = _get_client_ip(request)

    # --- Rate limiting ---
    if not _retell_limiter.is_allowed(client_ip):
        logger.warning("Retell rate limit exceeded for IP %s", client_ip)
        raise HTTPException(
            status_code=429,
            detail="Too many requests – Retell webhook rate limit exceeded",
            headers={"Retry-After": str(_retell_limiter.window_seconds)},
        )

    # --- Signature check ---
    retell_signature = request.headers.get("Retell-Signature", "")
    if not retell_signature:
        logger.warning("Missing Retell-Signature from IP %s", client_ip)
        raise HTTPException(status_code=403, detail="Missing Retell signature")

    raw_body = await request.body()

    try:
        expected = _compute_retell_signature(_get_retell_webhook_secret(), raw_body)
    except RuntimeError as exc:
        logger.error("Retell secret config error: %s", exc)
        raise HTTPException(status_code=500, detail="Server configuration error")

    # Constant-time comparison to prevent timing attacks
    if not hmac.compare_digest(expected, retell_signature.lower()):
        logger.warning("Invalid Retell signature from IP %s", client_ip)
        raise HTTPException(status_code=403, detail="Invalid Retell signature")

    logger.debug("Retell signature verified for request from %s", client_ip)


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _get_client_ip(request: Request) -> str:
    """Return the real client IP, respecting common proxy headers."""
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    if request.client:
        return request.client.host
    return "unknown"


# ---------------------------------------------------------------------------
# Global rate-limiting middleware
# ---------------------------------------------------------------------------

class GlobalRateLimitMiddleware(BaseHTTPMiddleware):
    """
    ASGI middleware that applies a global per-IP rate limit to every request.
    Specific webhook routes get tighter limits via their own dependencies.
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable):
        client_ip = _get_client_ip(request)

        if not _global_limiter.is_allowed(client_ip):
            logger.warning("Global rate limit exceeded for IP %s", client_ip)
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests"},
                headers={"Retry-After": str(_global_limiter.window_seconds)},
            )

        response = await call_next(request)
        # Expose remaining quota in response headers (optional but helpful)
        remaining = _global_limiter.remaining(client_ip)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response


# ---------------------------------------------------------------------------
# Security headers middleware
# ---------------------------------------------------------------------------

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds defensive HTTP security headers to every response."""

    async def dispatch(self, request: Request, call_next: Callable):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response
```

```python
# File: voice_ai_assistant/security/__init__.py

from .webhook_security import (
    verify_twilio_signature,
    verify_retell_signature,
    GlobalRateLimitMiddleware,
    SecurityHeadersMiddleware,
    InMemoryRateLimiter,
)

__all__ = [
    "verify_twilio_signature",
    "verify_retell_signature",
    "GlobalRateLimitMiddleware",
    "SecurityHeadersMiddleware",
    "InMemoryRateLimiter",
]
```

```python
# File: voice_ai_assistant/main.py

"""
Application entry-point.  Wires together all routers, middleware, and
security dependencies.
"""

import logging
import os

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from voice_ai_assistant.security import (
    GlobalRateLimitMiddleware,
    SecurityHeadersMiddleware,
    verify_twilio_signature,
    verify_retell_signature,
)

# Import routers (assumed to exist from previous implementation steps)
# from voice_ai_assistant.routers import call_transfer, webhook

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app() -> FastAPI:
    app = FastAPI(
        title="Voice AI Assistant",
        version="1.0.0",
        # Disable automatic /docs in production if desired
        docs_url="/docs" if os.getenv("ENV", "development") != "production" else None,
        redoc_url=None,
    )

    # ---- Middleware (order matters: outermost = first to run) ----
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(GlobalRateLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "").split(","),
        allow_methods=["POST"],  # webhooks only need POST
        allow_headers=["*"],
    )

    # ---- Twilio webhook routes (signature-verified) ----
    # Example: include the call_transfer router with Twilio verification
    # app.include_router(
    #     call_transfer.router,
    #     prefix="/twilio",
    #     dependencies=[Depends(verify_twilio_signature)],
    # )

    # ---- Retell webhook routes (HMAC-verified) ----
    # app.include_router(
    #     webhook.router,
    #     prefix="/webhook",
    #     dependencies=[Depends(verify_retell_signature)],
    # )

    @app.get("/health", tags=["ops"])
    async def health_check():
        return {"status": "ok"}

    logger.info("Voice AI Assistant application created")
    return app


app = create_app()
```

```python
# File: tests/test_webhook_security.py

"""
Unit tests for webhook signature verification and rate limiting.
Run with:  pytest tests/test_webhook_security.py -v
"""

import hashlib
import hmac
import time
import os
import pytest

# Set dummy env vars before importing the module under test
os.environ.setdefault("TWILIO_AUTH_TOKEN", "test_twilio_token_32chars_padding00")
os.environ.setdefault("RETELL_WEBHOOK_SECRET", "test_retell_secret")
os.environ.setdefault("TWILIO_RATE_LIMIT_MAX", "5")
os.environ.setdefault("RETELL_RATE_LIMIT_MAX", "5")
os.environ.setdefault("GLOBAL_RATE_LIMIT_MAX", "10")

from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI, Depends
from fastapi.responses import PlainTextResponse

from voice_ai_assistant.security.webhook_security import (
    verify_twilio_signature,
    verify_retell_signature,
    InMemoryRateLimiter,
    GlobalRateLimitMiddleware,
    SecurityHeadersMiddleware,
    _compute_retell_signature,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_retell_signature(body: bytes, secret: str = "test_retell_secret") -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def _make_twilio_signature(url: str, params: dict, token: str) -> str:
    from twilio.request_validator import RequestValidator
    v = RequestValidator(token)
    return v.compute_signature(url, params)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def twilio_app():
    """Minimal FastAPI app with Twilio verification dependency."""
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.post("/twilio/test", dependencies=[Depends(verify_twilio_signature)])
    async def twilio_endpoint():
        return PlainTextResponse("ok")

    return app


@pytest.fixture
def retell_app():
    """Minimal FastAPI app with Retell verification dependency."""
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.post("/retell/test", dependencies=[Depends(verify_retell_signature)])
    async def retell_endpoint():
        return PlainTextResponse("ok")

    return app


@pytest.fixture
def rate_limited_app():
    """App with global rate-limit middleware."""
    app = FastAPI()