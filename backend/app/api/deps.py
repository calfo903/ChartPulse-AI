"""Shared FastAPI dependencies: DB session and current-user resolution."""
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..core.ratelimit import rate_limiter
from ..core.security import decode_token
from ..db.models import User
from ..db.session import get_db

bearer = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    try:
        user_id = decode_token(credentials.credentials)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user")
    return user


def enforce_rate_limit(bucket: str, per_minute: int):
    """Dependency factory: per-user (or per-IP when anonymous) token bucket."""

    def dependency(request: Request) -> None:
        identity = "anonymous"
        auth = request.headers.get("authorization", "")
        if auth.startswith("Bearer "):
            try:
                identity = decode_token(auth.removeprefix("Bearer ").strip())
            except Exception:
                identity = "anonymous"
        if identity == "anonymous":
            client = request.client.host if request.client else "unknown"
            identity = f"ip:{client}"
        allowed, retry_after = rate_limiter.bucket(f"{bucket}:{identity}", per_minute).try_take()
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(max(1, int(retry_after)))},
            )

    return dependency
