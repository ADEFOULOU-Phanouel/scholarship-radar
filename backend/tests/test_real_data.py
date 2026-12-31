"""The real scholarships served by the API, and the rules added for them.

Dates in these tests are those published on the official pages on 30 December 2026.
"""

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.scholarships.eligibility import (
    INSTITUTION_DEADLINE_FACTOR,
    age_on,
    call_status,
    condition_checks,
    language_access,
    publication_problems,
    score_scholarship,
)
from app.scholarships.models import CallStatus, Scholarship, StudentProfile
from app.scholarships.repository import InMemoryRepository
from app.scholarships.routes import get_now
from app.scoring import Criterion

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
REAL = InMemoryRepository.from_file()

EIFFEL = UUID("30000000-0000-0000-0000-000000000001")
DEAI = UUID("30000000-0000-0000-0000-000000000002")
CMU = UUID("30000000-0000-0000-0000-000000000003")
AISS = UUID("30000000-0000-0000-0000-000000000004")
AIMS = UUID("30000000-0000-0000-0000-000000000005")
TURKIYE = UUID("30000000-0000-0000-0000-000000000006")

# A Beninese student finishing a three-year licence (180 ECTS) in AI.
BENIN_L3 = StudentProfile(
    nationality="BJ",
    residence_country="BJ",
    target_levels=["master"],
    domains=["informatique-ia"],
    languages=["fr"],
    prior_degree_years=3,
)


def sheet(scholarship_id: UUID) -> Scholarship:
    found = REAL.get_published(scholarship_id)
    assert found is not None
    return found


def make(**overrides) -> Scholarship:
    data = {
        "id": uuid4(),
        "name": "Bourse de test",
        "provider": "Organisme de test",
        "provider_kind": "government",
        "levels": ["master"],
        "scholarship_type": "excellence",
        "deadline": "2027-03-01T12:00:00+00:00",
        "official_url": "https://example.org/test",
        "verified_at": "2026-12-20T10:00:00+00:00",
        "status": "published",
    }
    data.update(overrides)
    return Scholarship.model_validate(data)


# --- The data file -----------------------------------------------------------------


def test_every_real_sheet_is_published_sourced_and_not_a_sample():
    sheets = REAL.list_published()
    assert len(sheets) == 6
    for s in sheets:
        assert not s.is_sample, s.name
        assert publication_problems(s) == [], s.name
        assert str(s.official_url).startswith("https://"), s.name
        assert "example.org" not in str(s.official_url), s.name
        assert s.summary, s.name


def test_real_sheets_have_consistent_dates():
    for s in REAL.list_published():
        if s.opens_at:
            assert s.opens_at <= s.deadline.date(), s.name
        if s.early_deadline:
            assert s.early_deadline < s.deadline, s.name


# --- Call status -------------------------------------------------------------------


def test_call_status_of_real_sheets_on_30_december_2026():
    assert call_status(sheet(DEAI), NOW) == CallStatus.OPEN
    assert call_status(sheet(AIMS), NOW) == CallStatus.UPCOMING  # opens 4 January
    assert call_status(sheet(TURKIYE), NOW) == CallStatus.EXPECTED  # 2027 call not announced
    after = datetime(2027, 1, 19, tzinfo=UTC)
    assert call_status(sheet(DEAI), after) == CallStatus.CLOSED


# --- Eligibility conditions --------------------------------------------------------


def test_aims_needs_a_four_year_degree():
    result = score_scholarship(sheet(AIMS), BENIN_L3, NOW)
    assert not result.accessible
    assert result.reasons == ["Diplôme de 4 ans d'études exigé"]

    honours = BENIN_L3.model_copy(update={"prior_degree_years": 4})
    assert score_scholarship(sheet(AIMS), honours, NOW).accessible


def test_aims_needs_residence_in_africa():
    abroad = BENIN_L3.model_copy(update={"residence_country": "FR", "prior_degree_years": 4})
    result = score_scholarship(sheet(AIMS), abroad, NOW)
    assert result.reasons == ["Pays de résidence non éligible"]


def test_unknown_degree_length_is_not_eliminatory_but_shown_as_unknown():
    profile = BENIN_L3.model_copy(update={"prior_degree_years": None})
    assert score_scholarship(sheet(AIMS), profile, NOW).accessible
    checks = {c.label: c.status for c in condition_checks(sheet(AIMS), profile, NOW)}
    assert checks["Diplôme de 4 ans d'études au moins"] == "unknown"


@pytest.mark.parametrize(
    ("birth_date", "accessible"),
    [
        (date(1997, 1, 6), False),  # 30 on the deadline day
        (date(1997, 1, 7), True),  # still 29 on the deadline day
    ],
)
def test_eiffel_age_limit_is_checked_on_the_deadline_day(birth_date, accessible):
    profile = BENIN_L3.model_copy(update={"birth_date": birth_date})
    result = score_scholarship(sheet(EIFFEL), profile, NOW)
    assert result.accessible is accessible
    if not accessible:
        assert result.reasons == ["Âge maximum dépassé (29 ans)"]


def test_age_on_counts_birthdays():
    assert age_on(date(2000, 3, 1), date(2027, 2, 28)) == 26
    assert age_on(date(2000, 3, 1), date(2027, 3, 1)) == 27


# --- Language levels ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("levels", "expected", "status"),
    [
        ({}, 0.75, "unknown"),
        ({"en": "B1"}, 0.5, "not_met"),
        ({"en": "B2"}, 1.0, "met"),
        ({"en": "C1"}, 1.0, "met"),
    ],
)
def test_language_requirement_uses_the_declared_level(levels, expected, status):
    profile = BENIN_L3.model_copy(update={"language_levels": levels})
    deai = sheet(DEAI)
    assert language_access(deai, profile) == expected
    checks = {c.label: c.status for c in condition_checks(deai, profile, NOW)}
    assert checks["Anglais niveau B2 (IELTS Academic 5.5, TOEFL iBT 72)"] == status
    # A level too low is a test to pass, never a closed door.
    assert score_scholarship(deai, profile, NOW).accessible


# --- Deadline kind and unconfirmed dates -------------------------------------------


def test_institution_deadline_halves_feasibility_and_says_why():
    student = make(deadline="2027-03-01T12:00:00+00:00")
    institution = make(deadline="2027-03-01T12:00:00+00:00", deadline_kind="institution")
    a = score_scholarship(student, BENIN_L3, NOW).breakdown[Criterion.FEASIBILITY]
    b = score_scholarship(institution, BENIN_L3, NOW).breakdown[Criterion.FEASIBILITY]
    assert b == pytest.approx(a * INSTITUTION_DEADLINE_FACTOR, abs=0.01)
    assert score_scholarship(institution, BENIN_L3, NOW).reasons == [
        "Date de l'établissement : votre propre date limite est plus tôt"
    ]


def test_unconfirmed_dates_are_flagged():
    reasons = score_scholarship(sheet(TURKIYE), BENIN_L3, NOW).reasons
    assert "Dates habituelles : l'édition à venir n'est pas encore annoncée" in reasons


# --- Model validation --------------------------------------------------------------


def test_amount_needs_a_period():
    with pytest.raises(ValidationError, match="amount_period"):
        make(amount=1400, currency="EUR")


def test_amount_and_currency_go_together():
    with pytest.raises(ValidationError, match="amount and currency"):
        make(amount=1400, amount_period="month")


def test_early_deadline_must_come_first_and_be_explained():
    with pytest.raises(ValidationError, match="before deadline"):
        make(early_deadline="2027-03-02T12:00:00+00:00", early_deadline_label="Anticipée")
    with pytest.raises(ValidationError, match="early_deadline_label"):
        make(early_deadline="2027-02-01T12:00:00+00:00")


def test_opens_at_must_not_follow_the_deadline():
    with pytest.raises(ValidationError, match="opens_at"):
        make(opens_at="2027-03-02")


# --- API ---------------------------------------------------------------------------


@pytest.fixture
def client():
    app.dependency_overrides[get_now] = lambda: NOW
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_serves_real_sheets_with_status_and_checks(client):
    response = client.post(
        "/api/scholarships/search",
        json={
            "profile": BENIN_L3.model_dump(mode="json"),
            "filters": {},
            "sort": "score",
        },
    )
    assert response.status_code == 200, response.text
    results = {r["scholarship"]["id"]: r for r in response.json()["results"]}
    # AIMS is listed but not accessible for a three-year licence.
    aims = results[str(AIMS)]
    assert aims["call_status"] == "upcoming"
    assert aims["score"]["accessible"] is False
    deai = results[str(DEAI)]
    assert deai["call_status"] == "open"
    assert {"label": "Ouverte à toutes les nationalités", "status": "met"} in deai["score"][
        "checks"
    ]
    # Eiffel and Türkiye are open to every field: always listed.
    assert {str(EIFFEL), str(TURKIYE)} <= results.keys()


def test_api_detail_has_call_status(client):
    response = client.get(f"/api/scholarships/{TURKIYE}")
    assert response.status_code == 200
    assert response.json()["call_status"] == "expected"


def test_evaluate_gives_points_reasons_and_checks(client):
    response = client.post(
        f"/api/scholarships/{DEAI}/evaluate", json=BENIN_L3.model_dump(mode="json")
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["call_status"] == "open"
    score = body["score"]
    assert score["accessible"] is True
    assert abs(score["score"] - sum(score["breakdown"].values())) <= 0.5
    assert set(score["breakdown"]) == {
        "accessibility",
        "profile_fit",
        "recognition",
        "value",
        "feasibility",
    }
    statuses = {c["label"]: c["status"] for c in score["checks"]}
    assert statuses["Anglais niveau B2 (IELTS Academic 5.5, TOEFL iBT 72)"] == "unknown"
    assert statuses["Diplôme de 3 ans d'études au moins"] == "met"


def test_evaluate_explains_why_a_sheet_is_closed(client):
    response = client.post(
        f"/api/scholarships/{AIMS}/evaluate", json=BENIN_L3.model_dump(mode="json")
    )
    score = response.json()["score"]
    assert score["accessible"] is False
    assert score["reasons"] == ["Diplôme de 4 ans d'études exigé"]


def test_evaluate_unknown_sheet_is_404(client):
    response = client.post(f"/api/scholarships/{uuid4()}/evaluate", json={})
    assert response.status_code == 404


def test_evaluate_rejects_an_invalid_profile(client):
    response = client.post(f"/api/scholarships/{DEAI}/evaluate", json={"nationality": "Bénin"})
    assert response.status_code == 422
