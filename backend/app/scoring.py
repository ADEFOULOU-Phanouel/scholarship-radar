"""Relevance score (0-100) for scholarships, certifications and paid opportunities.

The score is a weighted sum of five public criteria. Each criterion receives a
sub-score between 0 and 1; the weights depend on the kind of offer
(see docs/cahier-des-charges.md, section "Score de pertinence").

An offer that fails an eliminatory condition (excluded nationality, country of
residence refused, ...) always scores 0 and is flagged as not accessible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum


class OfferKind(StrEnum):
    SCHOLARSHIP = "scholarship"
    CERTIFICATION = "certification"
    OPPORTUNITY = "opportunity"


class Criterion(StrEnum):
    ACCESSIBILITY = "accessibility"  # eligibility, accepted country, payment method
    PROFILE_FIT = "profile_fit"  # field, level, quiz goals
    RECOGNITION = "recognition"  # official / accredited body, reference publisher, CEFR, ECTS
    VALUE = "value"  # amount covered, cost (free = max), pay
    FEASIBILITY = "feasibility"  # time left before deadline, duration, weekly workload


# Points out of 100 for each criterion, per kind of offer.
WEIGHTS: dict[OfferKind, dict[Criterion, int]] = {
    OfferKind.SCHOLARSHIP: {
        Criterion.ACCESSIBILITY: 35,
        Criterion.PROFILE_FIT: 25,
        Criterion.RECOGNITION: 15,
        Criterion.VALUE: 15,
        Criterion.FEASIBILITY: 10,
    },
    OfferKind.CERTIFICATION: {
        Criterion.ACCESSIBILITY: 10,
        Criterion.PROFILE_FIT: 25,
        Criterion.RECOGNITION: 30,
        Criterion.VALUE: 20,
        Criterion.FEASIBILITY: 15,
    },
    OfferKind.OPPORTUNITY: {
        Criterion.ACCESSIBILITY: 30,
        Criterion.PROFILE_FIT: 25,
        Criterion.RECOGNITION: 15,
        Criterion.VALUE: 20,
        Criterion.FEASIBILITY: 10,
    },
}


@dataclass
class ScoreResult:
    score: int
    accessible: bool
    breakdown: dict[Criterion, float] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)


def relevance_score(
    kind: OfferKind,
    subscores: dict[Criterion, float],
    *,
    eliminatory_failures: list[str] | None = None,
) -> ScoreResult:
    """Compute the 0-100 relevance score and its per-criterion breakdown.

    ``subscores`` maps each criterion to a value in [0, 1]; a missing criterion
    counts as 0. ``eliminatory_failures`` lists the eliminatory conditions the
    user does not meet; if it is not empty the score is 0.
    """
    failures = eliminatory_failures or []
    if failures:
        return ScoreResult(score=0, accessible=False, reasons=list(failures))

    weights = WEIGHTS[kind]
    breakdown: dict[Criterion, float] = {}
    for criterion, weight in weights.items():
        value = subscores.get(criterion, 0.0)
        _check_subscore(criterion, value)
        breakdown[criterion] = round(weight * float(value), 2)

    return ScoreResult(
        score=_round_half_up(sum(breakdown.values())), accessible=True, breakdown=breakdown
    )


def _check_subscore(criterion: Criterion, value: object) -> None:
    # bool is a subclass of int: reject it explicitly, True must not count as 1.
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{criterion.value} must be a number, got {value!r}")
    if math.isnan(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{criterion.value} must be between 0 and 1, got {value}")


def _round_half_up(value: float) -> int:
    # Python's round() rounds halves to even (84.5 -> 84); scores round halves up.
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def deadline_feasibility(deadline: date, today: date, comfortable_days: int = 60) -> float:
    """Sub-score for time left before a deadline.

    1 at ``comfortable_days`` or more, 0 once the deadline is reached.
    """
    if comfortable_days <= 0:
        raise ValueError("comfortable_days must be positive")
    days_left = (deadline - today).days
    if days_left <= 0:
        return 0.0
    return min(days_left / comfortable_days, 1.0)


def cost_value(cost_eur: float, max_cost_eur: float = 300.0) -> float:
    """Sub-score for a certification cost: free = 1, ``max_cost_eur`` or more = 0."""
    if cost_eur < 0 or max_cost_eur <= 0:
        raise ValueError("cost_eur must be >= 0 and max_cost_eur > 0")
    if cost_eur == 0:
        return 1.0
    return max(0.0, 1.0 - cost_eur / max_cost_eur)
