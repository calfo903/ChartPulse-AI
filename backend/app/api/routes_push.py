"""Push registration: device tokens for FCM delivery (v1.1).

Authenticated endpoints only — a device token is always bound to the
registering user, never accepted unauthenticated. Registering the same token
twice is idempotent.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import DeviceToken, User
from ..db.session import get_db
from .deps import get_current_user

router = APIRouter(prefix="/v1/push", tags=["push"])


class RegisterIn(BaseModel):
    token: str = Field(min_length=16, max_length=4096)
    platform: str = Field(default="android", pattern="^(android|ios|web)$")


@router.post("/register", status_code=201)
def register(body: RegisterIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    existing = db.execute(
        select(DeviceToken).where(DeviceToken.user_id == user.id, DeviceToken.token == body.token)
    ).scalars().first()
    if existing is None:
        db.add(DeviceToken(user_id=user.id, token=body.token, platform=body.platform))
        db.commit()
    return {"registered": True}


@router.post("/unregister", status_code=200)
def unregister(body: RegisterIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    row = db.execute(
        select(DeviceToken).where(DeviceToken.user_id == user.id, DeviceToken.token == body.token)
    ).scalars().first()
    if row is None:
        raise HTTPException(404, detail="token not registered")
    db.delete(row)
    db.commit()
    return {"unregistered": True}


@router.get("/devices")
def devices(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.execute(select(DeviceToken).where(DeviceToken.user_id == user.id)).scalars().all()
    return [
        {"id": r.id, "platform": r.platform, "registered_at": r.created_at.isoformat()}
        for r in rows
    ]
