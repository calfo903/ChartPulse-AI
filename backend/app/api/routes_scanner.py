"""Scanner routes: server-side pre-filtering over a symbol universe."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..core.config import get_settings
from ..services.market_data import MarketDataError, evaluate_symbol, fetch_klines
from .deps import enforce_rate_limit, get_current_user

router = APIRouter(prefix="/v1/scanner", tags=["scanner"])


class ScanRequest(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=50)
    timeframe: str = "1h"
    filters: dict = Field(default_factory=dict, max_length=16)


class ScanResult(BaseModel):
    symbol: str
    passed: bool
    reasons: list[str]
    unsupported_filters: list[str]
    price: float
    rsi: float | None
    data_source: str = "binance_public"


@router.post("/run", response_model=list[ScanResult],
             dependencies=[Depends(enforce_rate_limit("scanner", get_settings().rate_limit_scanner_per_minute))])
def run_scan(body: ScanRequest, user=Depends(get_current_user)) -> list[ScanResult]:
    settings = get_settings()
    if len(body.symbols) > settings.scanner_max_symbols_per_request:
        raise HTTPException(422, detail=f"max {settings.scanner_max_symbols_per_request} symbols per request")

    out: list[ScanResult] = []
    for sym in body.symbols[: settings.scanner_max_symbols_per_request]:
        try:
            klines = fetch_klines(sym, body.timeframe)
        except MarketDataError as e:
            out.append(ScanResult(
                symbol=sym.upper(), passed=False, reasons=[f"data unavailable: {e}"],
                unsupported_filters=[], price=0.0, rsi=None,
            ))
            continue
        if len(klines) < 30:
            out.append(ScanResult(
                symbol=sym.upper(), passed=False, reasons=["insufficient history"],
                unsupported_filters=[], price=klines[-1]["close"] if klines else 0.0, rsi=None,
            ))
            continue
        r = evaluate_symbol(klines, body.filters)
        out.append(ScanResult(
            symbol=sym.upper(), passed=r["passed"], reasons=r["reasons"],
            unsupported_filters=r["unsupported_filters"], price=r["price"], rsi=r["rsi"],
        ))
    return out
