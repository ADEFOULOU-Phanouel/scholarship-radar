"""Tests of the scholarships module (F01–F09), against the fictional sheets of tests/fixtures."""

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scholarships.calendar import reminder_schedule, to_ics
from app.scholarships.eligibility import (
    needs_reverification,
    publication_problems,
    score_scholarship,
)
from app.scholarships.models import Scholarship, StudentProfile
from app.scholarships.repository import InMemoryRepository
from app.scholarships.routes import get_now, get_repository

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
FIXTURES = InMemoryRepository.from_file(
    Path(__file__).with_name("fixtures") / "sample_scholarships.json"
)

MASTER_DATA = "20000000-0000-0000-0000-000000000001"
AGRONOMY_NEED_BASED = "20000000-0000-0000-0000-000000000002"
ALL_FIELDS_WAIVER = "20000000-0000-0000-0000-000000000003"
ROBOTICS_MOBILITY = "20000000-0000-0000-0000-000000000004"
HEALTH_EXCLUDES_BJ = "20000000-0000-0000-0000-000000000005"
CLOSED_LETTERS = "20000000-0000-0000-0000-000000000006"
DRAFT = "20000000-0000-0000-0000-000000000007"
BUSINESS_PARTIAL = "20000000-0000-0000-0000-000000000008"

BENIN_MASTER_AI = {
    "nationality": "BJ",
    "residence_country": "BJ",
    "target_levels": ["master"],
    "domains": ["informatique-ia"],
    "languages": ["fr"],
}


@pytest.fixture
def client():
    app.dependency_overrides[get_now] = lambda: NOW
    app.dependency_overrides[get_repository] = lambda: FIXTURES
    yield TestClient(app)
    app.dependency_overrides.clear()


def ids(response) -> list[str]:
    assert response.status_code == 200, response.text
    return [r["scholarship"]["id"] for r in response.json()["results"]]


def make(**overrides) -> Scholarship:
    data = {
        "id": uuid4(),
        "name": "Bourse de test",
        "provider": "Organisme de test",
        "provider_kind": "government",
        "levels": ["master"],
        "scholarship_type": "excellence",
        "covers": ["tuition", "stipend"],
        "deadline": "2027-03-01T12:00:00+00:00",
        "official_url": "https://example.org/test",
        "verified_at": "2026-11-30T12:00:00+00:00",
        "status": "published",
    }
    return Scholarship.model_validate(data | overrides)


# ------------------------------------------------------------------ filters (F02)


def test_open_to_benin_filter_excludes_sheet_that_excludes_benin(client):
    response = client.post(
        "/api/scholarships/search",
        json={"filters": {"open_to_nationality": "BJ", "all_domains": True}},
    )
    result = ids(response)
    assert HEALTH_EXCLUDES_BJ not in result
    assert AGRONOMY_NEED_BASED in result  # Bénin dans la liste des nationalités éligibles


def test_eligible_list_without_nationality_is_filtered_out():
    from app.scholarships.eligibility import nationality_allowed

    sheet = make(eligible_nationalities=["SN", "CI"])
    assert nationality_allowed(sheet, "BJ") is False
    assert nationality_allowed(sheet, "SN") is True
    assert nationality_allowed(make(), "BJ") is True
    assert nationality_allowed(make(), None) is None


def test_closed_scholarships_hidden_unless_requested(client):
    body = {"filters": {"all_domains": True}}
    assert CLOSED_LETTERS not in ids(client.post("/api/scholarships/search", json=body))
    body["filters"]["include_closed"] = True
    assert CLOSED_LETTERS in ids(client.post("/api/scholarships/search", json=body))


def test_drafts_are_never_listed_or_served(client):
    body = {"filters": {"all_domains": True, "include_closed": True}}
    assert DRAFT not in ids(client.post("/api/scholarships/search", json=body))
    assert client.get(f"/api/scholarships/{DRAFT}").status_code == 404


def test_default_list_follows_profile_domains(client):
    result = ids(client.post("/api/scholarships/search", json={"profile": BENIN_MASTER_AI}))
    assert MASTER_DATA in result
    assert ROBOTICS_MOBILITY in result
    assert ALL_FIELDS_WAIVER in result  # « tous domaines » passe toujours
    assert AGRONOMY_NEED_BASED not in result


def test_all_domains_flag_ignores_profile_domains(client):
    body = {"profile": BENIN_MASTER_AI, "filters": {"all_domains": True}}
    assert AGRONOMY_NEED_BASED in ids(client.post("/api/scholarships/search", json=body))


def test_text_search_ignores_accents_and_case(client):
    body = {"filters": {"q": "DONNEES", "all_domains": True}}
    assert ids(client.post("/api/scholarships/search", json=body)) == [MASTER_DATA]


def test_filter_by_type_level_and_country(client):
    body = {
        "filters": {"scholarship_type": "need_based", "level": "licence_3", "host_country": "SN"}
    }
    assert ids(client.post("/api/scholarships/search", json=body)) == [AGRONOMY_NEED_BASED]


def test_min_amount_compares_only_same_currency(client):
    body = {"filters": {"min_amount": 1200, "currency": "EUR", "all_domains": True}}
    assert ids(client.post("/api/scholarships/search", json=body)) == [ROBOTICS_MOBILITY]


# ------------------------------------------------------------------ sorting (F03)


def test_default_sort_is_closest_deadline_first(client):
    response = client.post("/api/scholarships/search", json={"filters": {"all_domains": True}})
    deadlines = [r["scholarship"]["deadline"] for r in response.json()["results"]]
    parsed = [datetime.fromisoformat(d) for d in deadlines]
    assert parsed == sorted(parsed)


def test_sort_by_amount_within_currency(client):
    body = {"sort": "amount", "filters": {"currency": "EUR", "all_domains": True}}
    assert ids(client.post("/api/scholarships/search", json=body)) == [
        ROBOTICS_MOBILITY,
        MASTER_DATA,
    ]


def test_sort_by_score_puts_best_match_first(client):
    body = {"profile": BENIN_MASTER_AI, "sort": "score"}
    response = client.post("/api/scholarships/search", json=body)
    scores = [r["score"]["score"] for r in response.json()["results"]]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 100 for s in scores)


@pytest.mark.parametrize(
    "body",
    [
        {"sort": "amount"},  # montant sans devise
        {"sort": "score"},  # score sans profil
        {"filters": {"min_amount": 100}},  # montant minimal sans devise
        {"page": 0},
        {"page_size": 500},
        {"filters": {"open_to_nationality": "benin"}},
        {"filters": {"level": "doctorat"}},
    ],
)
def test_invalid_searches_return_422(client, body):
    assert client.post("/api/scholarships/search", json=body).status_code == 422


def test_pagination(client):
    body = {"filters": {"all_domains": True}, "page_size": 2}
    first = client.post("/api/scholarships/search", json=body).json()
    second = client.post("/api/scholarships/search", json=body | {"page": 2}).json()
    assert first["total"] == second["total"] == 6
    assert len(first["results"]) == 2
    assert not {r["scholarship"]["id"] for r in first["results"]} & {
        r["scholarship"]["id"] for r in second["results"]
    }


# ------------------------------------------------------------------ score (F04, F42)


def test_excluded_nationality_scores_zero_and_is_flagged(client):
    profile = BENIN_MASTER_AI | {"domains": ["sante"]}
    response = client.post("/api/scholarships/search", json={"profile": profile})
    by_id = {r["scholarship"]["id"]: r["score"] for r in response.json()["results"]}
    assert by_id[HEALTH_EXCLUDES_BJ]["score"] == 0
    assert by_id[HEALTH_EXCLUDES_BJ]["accessible"] is False
    assert "Nationalité non éligible" in by_id[HEALTH_EXCLUDES_BJ]["reasons"]


def test_scholarship_type_never_changes_the_score():
    profile = StudentProfile.model_validate(BENIN_MASTER_AI)
    scores = {
        kind: score_scholarship(make(scholarship_type=kind), profile, NOW).score
        for kind in ["excellence", "need_based", "partial", "mobility", "assistantship"]
    }
    assert len(set(scores.values())) == 1, scores


def test_level_not_offered_is_eliminatory():
    profile = StudentProfile.model_validate(BENIN_MASTER_AI | {"target_levels": ["licence_1"]})
    result = score_scholarship(make(levels=["master"]), profile, NOW)
    assert result.score == 0
    assert "Niveau d'études non proposé" in result.reasons


# ------------------------------------------------------------------ validation (F09)


def test_publication_problems_lists_missing_source_fields():
    sheet = make(official_url=None, verified_at=None, deadline=None, status="draft")
    assert publication_problems(sheet) == [
        "Lien officiel manquant",
        "Date de vérification manquante",
        "Date limite manquante",
    ]
    assert publication_problems(make()) == []


def test_sheet_not_checked_for_30_days_needs_reverification(client):
    stale = client.get(f"/api/scholarships/{ALL_FIELDS_WAIVER}").json()  # vérifiée le 15 oct.
    fresh = client.get(f"/api/scholarships/{MASTER_DATA}").json()  # vérifiée le 25 nov.
    assert stale["needs_reverification"] is True
    assert fresh["needs_reverification"] is False
    assert needs_reverification(make(verified_at=None), NOW) is True


# ------------------------------------------------------------------ reminders (F05)


def test_reminders_at_j30_j7_j1_in_student_timezone(client):
    response = client.get(f"/api/scholarships/{MASTER_DATA}/reminders")
    assert response.status_code == 200
    reminders = {r["label"]: r["send_at"] for r in response.json()}
    # Date limite : 8 janvier 2027, 23 h 59 à Paris = 8 janvier à Porto-Novo.
    assert reminders == {
        "J-30": "2026-12-09T09:00:00+01:00",
        "J-7": "2027-01-01T09:00:00+01:00",
        "J-1": "2027-01-07T09:00:00+01:00",
    }


def test_deadline_day_depends_on_student_timezone():
    deadline = datetime.fromisoformat("2027-01-08T23:59:00+01:00")
    # À Kiritimati (UTC+14), cette date limite tombe déjà le 9 janvier.
    reminders = reminder_schedule(deadline, "Pacific/Kiritimati", NOW)
    j1 = next(r for r in reminders if r.label == "J-1")
    assert j1.send_at.isoformat() == "2027-01-08T09:00:00+14:00"


def test_past_reminders_are_skipped():
    deadline = datetime.fromisoformat("2027-01-08T23:59:00+01:00")
    later = datetime(2026, 12, 20, tzinfo=UTC)
    assert [r.label for r in reminder_schedule(deadline, "Africa/Porto-Novo", later)] == [
        "J-7",
        "J-1",
    ]


def test_unknown_timezone_is_rejected(client):
    url = f"/api/scholarships/{MASTER_DATA}/reminders?timezone=Mars/Olympus"
    assert client.get(url).status_code == 422


# ------------------------------------------------------------------ calendar (F07)


def test_ics_export_is_valid(client):
    response = client.get(f"/api/scholarships/{MASTER_DATA}/calendar.ics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/calendar")
    body = response.text
    assert body.startswith("BEGIN:VCALENDAR\r\n")
    assert body.endswith("END:VCALENDAR\r\n")
    assert "DTSTART:20270108T225900Z" in body
    assert body.count("BEGIN:VALARM") == 3
    for trigger in ("-P30D", "-P7D", "-P1D"):
        assert f"TRIGGER:{trigger}" in body
    assert all(len(line.encode()) <= 75 for line in body.split("\r\n"))


def test_ics_escapes_special_characters():
    body = to_ics(make(name="Bourse A, B; C"), NOW)
    unfolded = body.replace("\r\n ", "")
    assert "SUMMARY:Date limite : Bourse A\\, B\\; C" in unfolded


def test_unknown_scholarship_returns_404(client):
    assert client.get(f"/api/scholarships/{uuid4()}").status_code == 404
    assert client.get("/api/scholarships/not-a-uuid").status_code == 422


def test_foreign_teaching_language_costs_about_nine_points():
    # Décision après audit : la pénalité de langue est divisée par deux (17,5 -> 8,75 points).
    profile = StudentProfile.model_validate(BENIN_MASTER_AI)
    french = score_scholarship(make(teaching_languages=["fr"]), profile, NOW).score
    english = score_scholarship(make(teaching_languages=["en"]), profile, NOW).score
    assert 8 <= french - english <= 9
