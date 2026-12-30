"""API authentication (API Key + Supabase JWKS JWT) and sliding-window rate limiting."""

from __future__ import annotations

import hmac
import os
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request


@dataclass(frozen=True)
class AuthContext:
    """Resolved caller identity for an API request."""

    authenticated: bool
    method: str
    subject: str | None = None


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by client/user ID."""

    def __init__(self, window_sec: float = 60.0) -> None:
        self.window_sec = float(window_sec)
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int) -> tuple[bool, int, float]:
        """Record a hit if under limit. Returns (allowed, remaining, retry_after_sec)."""
        if max_requests <= 0:
            return True, 0, 0.0

        now = time.monotonic()
        cutoff = now - self.window_sec
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1.0, self.window_sec - (now - q[0]))
                return False, 0, round(retry_after, 1)
            q.append(now)
            remaining = max(0, max_requests - len(q))
            return True, remaining, 0.0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_JWKS_CLIENTS: dict[str, Any] = {}


def is_auth_required() -> bool:
    """Auth is enforced when REQUIRE_AUTH=1/true or when AI_API_SECRET is configured."""
    flag = os.environ.get("REQUIRE_AUTH", "0").strip().lower() in {"1", "true", "yes"}
    secret = os.environ.get("AI_API_SECRET", "").strip()
    return flag or bool(secret)


def _verify_supabase_jwt(token: str, jwks_url: str) -> dict[str, Any]:
    try:
        import jwt  # type: ignore[import-untyped]
    except ImportError as exc:
        raise HTTPException(
            status_code=501,
            detail="Supabase JWT verification requires PyJWT (`pip install pyjwt[crypto]`).",
        ) from exc

    client = _JWKS_CLIENTS.get(jwks_url)
    if client is None:
        client = jwt.PyJWKClient(jwks_url)
        _JWKS_CLIENTS[jwks_url] = client

    try:
        signing_key = client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            options={"verify_aud": False},
        )
        return dict(payload)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Invalid or expired Bearer token: {exc}") from exc


def verify_api_auth(request: Request) -> AuthContext:
    """Validate X-API-Key (BFF) or Supabase Bearer JWT when authentication is enabled."""
    if not is_auth_required():
        return AuthContext(authenticated=False, method="disabled", subject=None)

    expected_secret = os.environ.get("AI_API_SECRET", "").strip()
    api_key = request.headers.get("X-API-Key", "").strip()
    if expected_secret and api_key and hmac.compare_digest(api_key, expected_secret):
        return AuthContext(authenticated=True, method="api_key", subject="bff-service")

    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if expected_secret and token and hmac.compare_digest(token, expected_secret):
            return AuthContext(authenticated=True, method="api_key", subject="bff-service")
        jwks_url = os.environ.get("SUPABASE_JWKS_URL", "").strip()
        if jwks_url and token:
            payload = _verify_supabase_jwt(token, jwks_url)
            return AuthContext(
                authenticated=True,
                method="supabase_jwt",
                subject=str(payload.get("sub") or "supabase-user"),
            )

    raise HTTPException(
        status_code=401,
        detail="Unauthorized: provide a valid X-API-Key or Supabase Bearer JWT.",
    )


def client_rate_limit_key(request: Request, auth: AuthContext) -> str:
    """Derive a stable per-caller rate limit key."""
    if auth.subject and auth.method == "supabase_jwt":
        return f"user:{auth.subject}"
    forwarded_user = request.headers.get("X-User-Id", "").strip()
    if forwarded_user:
        return f"user:{forwarded_user}"
    forwarded_for = request.headers.get("X-Forwarded-For", "").strip()
    if forwarded_for:
        return f"ip:{forwarded_for.split(',')[0].strip()}"
    host = request.client.host if request.client else "unknown"
    return f"ip:{host}"
