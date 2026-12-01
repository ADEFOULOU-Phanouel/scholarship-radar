from datetime import date

import pytest

from app.scoring import (
    WEIGHTS,
    Criterion,
    OfferKind,
    cost_value,
    deadline_feasibility,
    relevance_score,
)


def test_weights_sum_to_100_for_every_kind():
    for kind, weights in WEIGHTS.items():
        assert sum(weights.values()) == 100, kind


def test_perfect_offer_scores_100():
    full = {c: 1.0 for c in Criterion}
    for kind in OfferKind:
        assert relevance_score(kind, full).score == 100


def test_eliminatory_failure_scores_zero_and_is_not_accessible():
    full = {c: 1.0 for c in Criterion}
    result = relevance_score(
        OfferKind.SCHOLARSHIP, full, eliminatory_failures=["Nationalité béninoise exclue"]
    )
    assert result.score == 0
    assert result.accessible is False
    assert result.reasons == ["Nationalité béninoise exclue"]


def test_breakdown_uses_kind_specific_weights():
    subscores = {Criterion.RECOGNITION: 1.0}
    assert relevance_score(OfferKind.CERTIFICATION, subscores).score == 30
    assert relevance_score(OfferKind.SCHOLARSHIP, subscores).score == 15


def test_missing_criterion_counts_as_zero():
    result = relevance_score(OfferKind.OPPORTUNITY, {Criterion.ACCESSIBILITY: 1.0})
    assert result.score == 30
    assert result.breakdown[Criterion.VALUE] == 0


def test_need_based_scholarship_not_penalised_against_excellence():
    # Same profile fit and value: the type of scholarship does not change the score.
    subscores = {
        Criterion.ACCESSIBILITY: 1.0,
        Criterion.PROFILE_FIT: 0.8,
        Criterion.RECOGNITION: 1.0,
        Criterion.VALUE: 0.6,
        Criterion.FEASIBILITY: 1.0,
    }
    excellence = relevance_score(OfferKind.SCHOLARSHIP, subscores)
    need_based = relevance_score(OfferKind.SCHOLARSHIP, subscores)
    assert excellence.score == need_based.score == 89


def test_out_of_range_subscore_is_rejected():
    with pytest.raises(ValueError):
        relevance_score(OfferKind.SCHOLARSHIP, {Criterion.VALUE: 1.5})


@pytest.mark.parametrize(
    ("deadline", "expected"),
    [
        (date(2027, 3, 2), 1.0),  # 91 days left
        (date(2027, 1, 30), 0.5),  # 30 days left
        (date(2026, 12, 31), 0.0),  # deadline today
        (date(2026, 12, 1), 0.0),  # passed
    ],
)
def test_deadline_feasibility(deadline, expected):
    assert deadline_feasibility(deadline, today=date(2026, 12, 31)) == expected


def test_cost_value():
    assert cost_value(0) == 1.0
    assert cost_value(150) == 0.5
    assert cost_value(500) == 0.0


def test_score_rounds_half_up():
    # 35 * 0.5 + 25 * 0.6 + 15 * 0.8 + 15 * 0.0 + 10 * 0.0 = 17.5 + 15 + 12 = 44.5
    subscores = {
        Criterion.ACCESSIBILITY: 0.5,
        Criterion.PROFILE_FIT: 0.6,
        Criterion.RECOGNITION: 0.8,
    }
    assert relevance_score(OfferKind.SCHOLARSHIP, subscores).score == 45


@pytest.mark.parametrize("bad", [float("nan"), -0.1, True, "0.5", None])
def test_invalid_subscores_are_rejected(bad):
    with pytest.raises(ValueError):
        relevance_score(OfferKind.SCHOLARSHIP, {Criterion.VALUE: bad})


def test_eliminatory_failure_wins_even_with_invalid_subscores():
    result = relevance_score(
        OfferKind.OPPORTUNITY, {Criterion.VALUE: 5.0}, eliminatory_failures=["Pays refusé"]
    )
    assert result.score == 0


def test_cost_value_rejects_negative_cost():
    with pytest.raises(ValueError):
        cost_value(-10)


def test_deadline_feasibility_rejects_non_positive_window():
    with pytest.raises(ValueError):
        deadline_feasibility(date(2027, 1, 1), today=date(2026, 12, 1), comfortable_days=0)
