from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.scoring import Criterion, OfferKind, relevance_score

app = FastAPI(
    title="Scholarship Radar API",
    description="Scholarships, certifications and paid opportunities, with a relevance score.",
    version="0.0.1",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ScoreRequest(BaseModel):
    kind: OfferKind
    subscores: dict[Criterion, float] = Field(default_factory=dict)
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
