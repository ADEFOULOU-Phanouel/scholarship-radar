"""Turn a scholarship and a student profile into eliminatory failures and score sub-scores.

The rules are public (cahier des charges, F42). The scholarship type (excellence,
need-based, partial...) is never an input: only access, fit, recognition, value and
feasibility count.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.scholarships.models import ProviderKind, Scholarship, StudentProfile
from app.scoring import Criterion, OfferKind, ScoreResult, deadline_feasibility, relevance_score

# Reconnaissance selon les normes : organismes officiels ou accrédités en tête.
RECOGNITION_BY_PROVIDER: dict[ProviderKind, float] = {
    ProviderKind.GOVERNMENT: 1.0,
    ProviderKind.INTERNATIONAL_ORG: 1.0,
    ProviderKind.UNIVERSITY: 1.0,
    ProviderKind.FOUNDATION: 0.9,
    ProviderKind.COMPANY: 0.6,
    ProviderKind.OTHER: 0.4,
}

# Valeur : part de chaque poste de dépense couvert (somme maximale = 1).
COVER_VALUE: dict[str, float] = {
    "tuition": 0.4,
    "stipend": 0.35,
    "travel": 0.1,
    "housing": 0.1,
    "insurance": 0.05,
}

REVERIFY_AFTER = timedelta(days=30)


def nationality_allowed(scholarship: Scholarship, nationality: str | None) -> bool | None:
    """True / False when known, None when the profile has no nationality."""
    if nationality is None:
        return None
    if nationality in scholarship.excluded_nationalities:
        return False
    if scholarship.eligible_nationalities is None:
        return True
    return nationality in scholarship.eligible_nationalities


def eliminatory_failures(
    scholarship: Scholarship, profile: StudentProfile, now: datetime
) -> list[str]:
    failures: list[str] = []
    if nationality_allowed(scholarship, profile.nationality) is False:
        failures.append("Nationalité non éligible")
    if profile.target_levels and not set(profile.target_levels) & set(scholarship.levels):
        failures.append("Niveau d'études non proposé")
    if scholarship.deadline is not None and scholarship.deadline <= now:
        failures.append("Date limite passée")
    return failures


def domain_fit(scholarship: Scholarship, profile: StudentProfile) -> float:
    if not profile.domains:
        return 0.7
    if not scholarship.domains:  # ouverte à tous les domaines
        return 0.7
    return 1.0 if set(profile.domains) & set(scholarship.domains) else 0.0


def language_access(scholarship: Scholarship, profile: StudentProfile) -> float:
    if not scholarship.teaching_languages or not profile.languages:
        return 1.0
    # Une langue d'enseignement non maîtrisée ne ferme pas la porte : elle s'apprend,
    # et un test de langue suffit souvent. Pénalité divisée par deux après audit
    # (docs/score-audit.md).
    return 1.0 if set(profile.languages) & set(scholarship.teaching_languages) else 0.75


def cover_value(scholarship: Scholarship) -> float:
    return min(1.0, sum(COVER_VALUE[c] for c in set(scholarship.covers)))


def score_scholarship(
    scholarship: Scholarship, profile: StudentProfile, now: datetime
) -> ScoreResult:
    failures = eliminatory_failures(scholarship, profile, now)
    if failures:
        return relevance_score(OfferKind.SCHOLARSHIP, {}, eliminatory_failures=failures)
    feasibility = (
        deadline_feasibility(scholarship.deadline.date(), now.date())
        if scholarship.deadline is not None
        else 0.5
    )
    subscores = {
        Criterion.ACCESSIBILITY: language_access(scholarship, profile),
        Criterion.PROFILE_FIT: domain_fit(scholarship, profile),
        Criterion.RECOGNITION: RECOGNITION_BY_PROVIDER[scholarship.provider_kind],
        Criterion.VALUE: cover_value(scholarship),
        Criterion.FEASIBILITY: feasibility,
    }
    return relevance_score(OfferKind.SCHOLARSHIP, subscores)


def needs_reverification(scholarship: Scholarship, now: datetime) -> bool:
    """F09: a published sheet not checked for 30 days is flagged."""
    return scholarship.verified_at is None or now - scholarship.verified_at > REVERIFY_AFTER


def publication_problems(scholarship: Scholarship) -> list[str]:
    """F09: what prevents a sheet from being published."""
    problems = []
    if scholarship.official_url is None:
        problems.append("Lien officiel manquant")
    if scholarship.verified_at is None:
        problems.append("Date de vérification manquante")
    if scholarship.deadline is None:
        problems.append("Date limite manquante")
    return problems
