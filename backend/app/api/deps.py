"""Shared FastAPI dependencies for auth and rate limiting."""

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.database.session import get_db
from app.models.entities import User
from app.security.auth import decode_access_token
from app.security.rate_limit import rate_limiter


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(request: Request) -> None:
    """Apply general per-IP sliding window limit."""
    settings = get_settings()
    key = f"gen:{_client_ip(request)}"
    allowed, retry_after = rate_limiter.check(key, settings.rate_limit_requests_per_minute, 60)
    if not allowed:
        raise AppError(
            "Too many requests. Please wait a moment and try again.",
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            details={"retry_after_seconds": retry_after},
        )


def enforce_analysis_rate_limit(request: Request) -> None:
    """Apply stricter per-IP limit for compute-intensive analysis/parsing endpoints."""
    settings = get_settings()
    key = f"anl:{_client_ip(request)}"
    allowed, retry_after = rate_limiter.check(key, settings.rate_limit_analyze_per_minute, 60)
    if not allowed:
        raise AppError(
            "Analysis rate limit reached. Please retry shortly.",
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            details={"retry_after_seconds": retry_after},
        )


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate an optional logged-in user via Bearer JWT."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError("Authentication required.", code="UNAUTHORIZED", status_code=401)
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise AppError("Invalid or expired session token.", code="INVALID_TOKEN", status_code=401)
    user = db.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise AppError("Account not found or inactive.", code="UNAUTHORIZED", status_code=401)
    return user
