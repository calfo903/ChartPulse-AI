"""Alerts: CRUD, condition evaluation and event history.

Duplicate-alert protection: an alert cannot re-trigger within its cooldown
window. Push delivery is best-effort and honestly statused (pending/disabled).
"""
import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Alert, AlertEvent, User, utcnow
from ..db.session import get_db
from .deps import get_current_user

router = APIRouter(prefix="/v1/alerts", tags=["alerts"])

VALID_KINDS = {"price_above", "price_below", "cross_above", "cross_below", "rsi_above", "rsi_below", "volume_spike"}


class AlertIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    kind: str
    params: dict = Field(default_factory=dict, max_length=16)
    cooldown_minutes: int = Field(default=60, ge=1, le=60 * 24 * 7)


class AlertOut(BaseModel):
    id: int
    symbol: str
    kind: str
    params: dict
    enabled: bool
    cooldown_minutes: int
    last_triggered_at: datetime | None


def _to_out(a: Alert) -> AlertOut:
    return AlertOut(
        id=a.id, symbol=a.symbol, kind=a.kind, params=json.loads(a.params_json or "{}"),
        enabled=a.enabled, cooldown_minutes=a.cooldown_minutes, last_triggered_at=a.last_triggered_at,
    )


@router.post("", response_model=AlertOut, status_code=201)
def create_alert(body: AlertIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> AlertOut:
    if body.kind not in VALID_KINDS:
        raise HTTPException(422, detail=f"kind must be one of {sorted(VALID_KINDS)}")
    a = Alert(user_id=user.id, symbol=body.symbol.upper(), kind=body.kind,
              params_json=json.dumps(body.params), cooldown_minutes=body.cooldown_minutes)
    db.add(a)
    db.commit()
    db.refresh(a)
    return _to_out(a)


@router.get("", response_model=list[AlertOut])
def list_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[AlertOut]:
    rows = db.execute(select(Alert).where(Alert.user_id == user.id).order_by(Alert.id)).scalars().all()
    return [_to_out(a) for a in rows]


@router.delete("/{alert_id}", status_code=204)
def delete_alert(alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    a = db.get(Alert, alert_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(404, detail="alert not found")
    db.delete(a)
    db.commit()


def evaluate_condition(kind: str, params: dict, price: float, rsi: float | None = None, volume_ratio: float | None = None) -> bool:
    """Pure condition evaluator shared by the scheduler and tests."""
    if kind == "price_above":
        threshold = float(params.get("price", float("nan")))
        return price > threshold
    if kind == "price_below":
        threshold = float(params.get("price", float("nan")))
        return price < threshold
    if kind in ("rsi_above", "rsi_below"):
        if rsi is None:
            return False
        threshold = float(params.get("threshold", 70 if kind == "rsi_above" else 30))
        return rsi > threshold if kind == "rsi_above" else rsi < threshold
    if kind == "volume_spike":
        if volume_ratio is None:
            return False
        return volume_ratio >= float(params.get("ratio", 1.5))
    if kind in ("cross_above", "cross_below"):
        return bool(params.get("crossed", False))
    return False


def maybe_trigger(db: Session, alert: Alert, price: float, rsi: float | None = None,
                  volume_ratio: float | None = None) -> AlertEvent | None:
    """Evaluate one alert; respects the cooldown window (duplicate protection)."""
    if not alert.enabled:
        return None
    now = datetime.now(timezone.utc)
    if alert.last_triggered_at is not None:
        if now - alert.last_triggered_at < timedelta(minutes=alert.cooldown_minutes):
            return None
    params = json.loads(alert.params_json or "{}")
    if not evaluate_condition(alert.kind, params, price, rsi, volume_ratio):
        return None
    event = AlertEvent(alert_id=alert.id, triggered_at=utcnow(), price=price,
                       message=f"{alert.kind} triggered on {alert.symbol} at {price}",
                       push_status="pending")
    alert.last_triggered_at = now
    db.add(event)
    db.commit()
    db.refresh(event)
    # Best-effort push (FCM HTTP v1). Statuses are honest: sent / fcm_disabled /
    # no_devices / error_* — never a fabricated "delivered".
    try:
        from ..services.fcm import notify_user
        statuses = notify_user(db, alert.user_id, "ChartPulse AI alert", event.message,
                               {"alert_id": str(alert.id), "symbol": alert.symbol})
        event.push_status = ",".join(statuses) if statuses else "no_devices"
        db.commit()
    except Exception:
        event.push_status = "error_push"
        db.commit()
    return event


def get_settings_fcm() -> bool:
    """Kept for operator diagnostics: true only when a service account is set."""
    from ..core.config import get_settings
    s = get_settings()
    return bool(s.fcm_enabled and (s.fcm_service_account_json or s.fcm_service_account_file))


@router.get("/{alert_id}/events")
def alert_events(alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    a = db.get(Alert, alert_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(404, detail="alert not found")
    events = db.execute(
        select(AlertEvent).where(AlertEvent.alert_id == alert_id).order_by(AlertEvent.triggered_at.desc()).limit(100)
    ).scalars().all()
    return [
        {"id": e.id, "triggered_at": e.triggered_at.isoformat(), "price": e.price, "message": e.message, "push_status": e.push_status}
        for e in events
    ]
