"""Cloud sync routes: watchlists and analysis-history (authenticated)."""
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import AnalysisReport, User, Watchlist, WatchlistItem
from ..db.session import get_db
from .deps import get_current_user

router = APIRouter(prefix="/v1", tags=["sync"])


# ------------------------------------------------------------- watchlists

class WatchlistIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    symbols: list[str] = Field(default_factory=list, max_length=200)


class WatchlistOut(BaseModel):
    id: int
    name: str
    symbols: list[str]


@router.post("/watchlists", response_model=WatchlistOut, status_code=201)
def create_watchlist(body: WatchlistIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> WatchlistOut:
    wl = Watchlist(user_id=user.id, name=body.name)
    db.add(wl)
    db.flush()
    for i, sym in enumerate(body.symbols):
        db.add(WatchlistItem(watchlist_id=wl.id, symbol=sym.upper(), position=i))
    db.commit()
    db.refresh(wl)
    return WatchlistOut(id=wl.id, name=wl.name, symbols=[s.upper() for s in body.symbols])


@router.get("/watchlists", response_model=list[WatchlistOut])
def list_watchlists(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[WatchlistOut]:
    rows = db.execute(select(Watchlist).where(Watchlist.user_id == user.id)).scalars().all()
    out = []
    for wl in rows:
        items = db.execute(
            select(WatchlistItem).where(WatchlistItem.watchlist_id == wl.id).order_by(WatchlistItem.position)
        ).scalars().all()
        out.append(WatchlistOut(id=wl.id, name=wl.name, symbols=[i.symbol for i in items]))
    return out


@router.delete("/watchlists/{wl_id}", status_code=204)
def delete_watchlist(wl_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    wl = db.get(Watchlist, wl_id)
    if wl is None or wl.user_id != user.id:
        raise HTTPException(404, detail="watchlist not found")
    db.delete(wl)
    db.commit()


# ------------------------------------------------------- analysis history

class HistoryIn(BaseModel):
    symbol: str = Field(max_length=32)
    timeframe: str = Field(max_length=8)
    provider_id: str = Field(max_length=32)
    data_freshness: str = Field(max_length=16)
    report: dict
    evidence: dict = Field(default_factory=dict)
    ai_provider: str | None = None
    ai_model: str | None = None


class HistoryOut(BaseModel):
    id: int
    symbol: str
    timeframe: str
    analysis_timestamp: str
    is_favorite: bool


@router.post("/history", response_model=HistoryOut, status_code=201)
def save_report(body: HistoryIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> HistoryOut:
    r = AnalysisReport(
        user_id=user.id, symbol=body.symbol.upper(), timeframe=body.timeframe,
        provider_id=body.provider_id, data_freshness=body.data_freshness,
        report_json=json.dumps(body.report), evidence_json=json.dumps(body.evidence),
        ai_provider=body.ai_provider, ai_model=body.ai_model,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return HistoryOut(id=r.id, symbol=r.symbol, timeframe=r.timeframe,
                      analysis_timestamp=r.analysis_timestamp.isoformat(), is_favorite=r.is_favorite)


@router.get("/history", response_model=list[HistoryOut])
def list_history(symbol: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[HistoryOut]:
    stmt = select(AnalysisReport).where(AnalysisReport.user_id == user.id)
    if symbol:
        stmt = stmt.where(AnalysisReport.symbol == symbol.upper())
    rows = db.execute(stmt.order_by(AnalysisReport.analysis_timestamp.desc()).limit(200)).scalars().all()
    return [
        HistoryOut(id=r.id, symbol=r.symbol, timeframe=r.timeframe,
                   analysis_timestamp=r.analysis_timestamp.isoformat(), is_favorite=r.is_favorite)
        for r in rows
    ]


@router.delete("/history/{report_id}", status_code=204)
def delete_report(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    r = db.get(AnalysisReport, report_id)
    if r is None or r.user_id != user.id:
        raise HTTPException(404, detail="report not found")
    db.delete(r)
    db.commit()
