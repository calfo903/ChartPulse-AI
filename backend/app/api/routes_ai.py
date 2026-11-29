"""AI proxy routes.

The backend holds provider credentials server-side; the mobile client never
sees keys. Every narrative passes THREE gates before it is returned:
  1. request size caps + prompt-injection sanitization,
  2. provider call with timeout/cancellation,
  3. strict schema validation + numeric grounding against the evidence bundle.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..core.ai_validation import (
    SYSTEM_PROMPT,
    build_user_data_block,
    numeric_grounding_check,
    sanitize_user_text,
    validate_narrative_schema,
)
from ..core.config import get_settings
from ..db.models import ApiUsage
from ..db.session import get_db
from ..services.ai_provider import ProviderError, call_provider_narrative
from .deps import enforce_rate_limit, get_current_user

router = APIRouter(prefix="/v1/ai", tags=["ai"])


class NarrativeRequest(BaseModel):
    evidence_bundle: dict = Field(max_length=64)
    user_note: str | None = Field(default=None, max_length=4_000)
    include_entry_levels: bool = False


class NarrativeResponse(BaseModel):
    narrative: dict
    provider: str
    model: str
    grounding_violations: list[str] = []


@router.post("/narrative", response_model=NarrativeResponse,
             dependencies=[Depends(enforce_rate_limit("ai", get_settings().rate_limit_ai_per_minute))])
def narrative(
    body: NarrativeRequest,
    request: Request,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NarrativeResponse:
    import json

    settings = get_settings()
    evidence_bytes = len(json.dumps(body.evidence_bundle).encode())
    if evidence_bytes > settings.ai_max_evidence_bytes:
        raise HTTPException(413, detail="Evidence bundle too large")

    user_block = build_user_data_block(sanitize_user_text(body.user_note))
    instructions = (
        "Render an analysis narrative from the evidence bundle below. "
        f"Include entry/stop/target discussion: {body.include_entry_levels}. "
        "Respond with strict JSON: {bias, summary, scenario_bullish, scenario_bearish, "
        "scenario_neutral, key_levels: [numbers from the bundle], caveats: [strings]}."
    )
    prompt = (
        f"{instructions}\n\n{user_block}\n\n"
        f"<evidence_bundle>\n{json.dumps(body.evidence_bundle)}\n</evidence_bundle>"
    )

    provider = settings.ai_default_provider
    attempts = 0
    last_error: str | None = None
    while attempts < 2:
        attempts += 1
        try:
            raw, model, usage = call_provider_narrative(provider, SYSTEM_PROMPT, prompt)
        except ProviderError as e:
            last_error = str(e)
            continue
        payload, schema_error = validate_narrative_schema(raw)
        if schema_error is not None:
            last_error = f"schema rejected: {schema_error}"
            continue
        violations = numeric_grounding_check(
            json.dumps(payload, ensure_ascii=False), body.evidence_bundle,
        )
        if violations:
            last_error = f"ungrounded numbers: {violations[:5]}"
            continue

        db.add(ApiUsage(
            user_id=user.id, route="/v1/ai/narrative", provider=provider, model=model,
            prompt_tokens=usage.get("prompt_tokens", 0), completion_tokens=usage.get("completion_tokens", 0),
        ))
        db.commit()
        return NarrativeResponse(narrative=payload, provider=provider, model=model)

    db.add(ApiUsage(user_id=user.id, route="/v1/ai/narrative", provider=provider))
    db.commit()
    raise HTTPException(502, detail=f"AI provider output rejected: {last_error}")


@router.get("/providers")
def providers(user=Depends(get_current_user)) -> dict:
    settings = get_settings()
    return {
        "providers": [
            {"name": "openai", "configured": bool(settings.openai_api_key)},
            {"name": "anthropic", "configured": bool(settings.anthropic_api_key)},
            {"name": "gemini", "configured": bool(settings.gemini_api_key)},
        ],
        "default": settings.ai_default_provider,
    }
