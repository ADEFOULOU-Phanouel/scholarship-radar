import os
from typing import Annotated

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StrictFloat

from app.scholarships.routes import router as scholarships_router
from app.scoring import Criterion, OfferKind, relevance_score

app = FastAPI(
    title="Scholarship Radar API",
    description="Scholarships, certifications and paid opportunities, with a relevance score.",
    version="0.1.0",
)

app.include_router(scholarships_router)


def allowed_origins() -> list[str]:
    """Sites allowed to call the API, comma-separated in ALLOWED_ORIGINS."""
    raw = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000")
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


Subscore = Annotated[StrictFloat | Annotated[int, Field(strict=True)], Field(ge=0, le=1)]


class ScoreRequest(BaseModel):
    kind: OfferKind
    subscores: dict[Criterion, Subscore] = Field(default_factory=dict)
    eliminatory_failures: list[str] = Field(default_factory=list)


class ScoreResponse(BaseModel):
    score: int
    accessible: bool
    breakdown: dict[Criterion, float]
    reasons: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/score", response_model=ScoreResponse)
def score(request: ScoreRequest) -> ScoreResponse:
    result = relevance_score(
        request.kind, request.subscores, eliminatory_failures=request.eliminatory_failures
    )
    return ScoreResponse(
        score=result.score,
        accessible=result.accessible,
        breakdown=result.breakdown,
        reasons=result.reasons,
    )
