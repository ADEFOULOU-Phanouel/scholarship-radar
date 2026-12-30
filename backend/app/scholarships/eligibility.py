"""Turn a scholarship and a student profile into eliminatory failures and score sub-scores.

The rules are public (cahier des charges, F42). The scholarship type (excellence,
need-based, partial...) is never an input: only access, fit, recognition, value and
feasibility count.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from app.scholarships.models import (
    CEFR_ORDER,
    CallStatus,
    ConditionCheck,
    DeadlineKind,
    ProviderKind,
    Scholarship,
    StudentProfile,
)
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

# The student's own date comes earlier than the institution's date, by an unknown margin:
# the time left is counted at half its value.
INSTITUTION_DEADLINE_FACTOR = 0.5

LANGUAGE_NAMES = {
    "fr": "Français",
    "en": "Anglais",
    "de": "Allemand",
    "es": "Espagnol",
    "pt": "Portugais",
    "it": "Italien",
    "tr": "Turc",
    "zh": "Chinois",
    "ar": "Arabe",
}


def call_status(scholarship: Scholarship, now: datetime) -> CallStatus:
    if scholarship.deadline is not None and scholarship.deadline <= now:
        return CallStatus.CLOSED
    if not scholarship.dates_confirmed:
        return CallStatus.EXPECTED
    if scholarship.opens_at is not None and scholarship.opens_at > now.date():
        return CallStatus.UPCOMING
    return CallStatus.OPEN


def age_on(birth_date: date, day: date) -> int:
    before_birthday = (day.month, day.day) < (birth_date.month, birth_date.day)
    return day.year - birth_date.year - before_birthday


def nationality_allowed(scholarship: Scholarship, nationality: str | None) -> bool | None:
    """True / False when known, None when the profile has no nationality."""
    if nationality is None:
        return None
    if nationality in scholarship.excluded_nationalities:
        return False
    if scholarship.eligible_nationalities is None:
        return True
    return nationality in scholarship.eligible_nationalities


def _status(ok: bool | None) -> str:
    return "unknown" if ok is None else ("met" if ok else "not_met")


def _age_ok(scholarship: Scholarship, profile: StudentProfile, now: datetime) -> bool | None:
    if scholarship.max_age is None or profile.birth_date is None:
        return None
    # The reference date is rarely published: the deadline day is used.
    day = scholarship.deadline.date() if scholarship.deadline else now.date()
    return age_on(profile.birth_date, day) <= scholarship.max_age


def _language_ok(level: str | None, min_level: str) -> bool | None:
    if level is None:
        return None
    return CEFR_ORDER.index(level) >= CEFR_ORDER.index(min_level)


def condition_checks(
    scholarship: Scholarship, profile: StudentProfile, now: datetime
) -> list[ConditionCheck]:
    """Each eligibility condition of the sheet, met / not met / unknown for this profile."""
    s, checks = scholarship, []
    everyone = s.eligible_nationalities is None and not s.excluded_nationalities
    checks.append(
        ConditionCheck(
            label="Ouverte à toutes les nationalités" if everyone else "Nationalité éligible",
            status=_status(nationality_allowed(s, profile.nationality)),
        )
    )
    if s.eligible_residence_countries is not None:
        ok = (
            None
            if profile.residence_country is None
            else profile.residence_country in s.eligible_residence_countries
        )
        checks.append(ConditionCheck(label="Pays de résidence éligible", status=_status(ok)))
    levels_ok = bool(set(profile.target_levels) & set(s.levels)) if profile.target_levels else None
    checks.append(ConditionCheck(label="Niveau d'études proposé", status=_status(levels_ok)))
    if s.domains:
        ok = bool(set(profile.domains) & set(s.domains)) if profile.domains else None
        checks.append(ConditionCheck(label="Domaine d'études proposé", status=_status(ok)))
    if s.min_prior_degree_years is not None:
        ok = (
            None
            if profile.prior_degree_years is None
            else profile.prior_degree_years >= s.min_prior_degree_years
        )
        checks.append(
            ConditionCheck(
                label=f"Diplôme de {s.min_prior_degree_years} ans d'études au moins",
                status=_status(ok),
            )
        )
    if s.max_age is not None:
        checks.append(
            ConditionCheck(
                label=f"{s.max_age} ans au maximum", status=_status(_age_ok(s, profile, now))
            )
        )
    for req in s.language_requirements:
        name = LANGUAGE_NAMES.get(req.language, req.language.upper())
        tests = f" ({', '.join(req.accepted_tests)})" if req.accepted_tests else ""
        checks.append(
            ConditionCheck(
                label=f"{name} niveau {req.min_level}{tests}",
                status=_status(
                    _language_ok(profile.language_levels.get(req.language), req.min_level)
                ),
            )
        )
    return checks


def eliminatory_failures(
    scholarship: Scholarship, profile: StudentProfile, now: datetime
) -> list[str]:
    """Conditions that close the door. A language level can still be reached: not eliminatory."""
    s, failures = scholarship, []
    if nationality_allowed(s, profile.nationality) is False:
        failures.append("Nationalité non éligible")
    if (
        s.eligible_residence_countries is not None
        and profile.residence_country is not None
        and profile.residence_country not in s.eligible_residence_countries
    ):
        failures.append("Pays de résidence non éligible")
    if profile.target_levels and not set(profile.target_levels) & set(s.levels):
        failures.append("Niveau d'études non proposé")
    if (
        s.min_prior_degree_years is not None
        and profile.prior_degree_years is not None
        and profile.prior_degree_years < s.min_prior_degree_years
    ):
        failures.append(f"Diplôme de {s.min_prior_degree_years} ans d'études exigé")
    if _age_ok(s, profile, now) is False:
        failures.append(f"Âge maximum dépassé ({s.max_age} ans)")
    if s.deadline is not None and s.deadline <= now:
        failures.append("Date limite passée")
    return failures


def domain_fit(scholarship: Scholarship, profile: StudentProfile) -> float:
    if not profile.domains:
        return 0.7
    if not scholarship.domains:  # ouverte à tous les domaines
        return 0.7
    return 1.0 if set(profile.domains) & set(scholarship.domains) else 0.0


def language_access(scholarship: Scholarship, profile: StudentProfile) -> float:
    if scholarship.language_requirements:
        # Level known and reached: 1. Known but too low: a test to pass, 0.5.
        # Unknown: 0.75, as for an undeclared teaching language.
        values = []
        for req in scholarship.language_requirements:
            ok = _language_ok(profile.language_levels.get(req.language), req.min_level)
            values.append(0.75 if ok is None else (1.0 if ok else 0.5))
        return min(values)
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
    notes = []
    if scholarship.deadline_kind == DeadlineKind.INSTITUTION:
        feasibility *= INSTITUTION_DEADLINE_FACTOR
        notes.append("Date de l'établissement : votre propre date limite est plus tôt")
    if not scholarship.dates_confirmed:
        notes.append("Dates habituelles : l'édition à venir n'est pas encore annoncée")
    subscores = {
        Criterion.ACCESSIBILITY: language_access(scholarship, profile),
        Criterion.PROFILE_FIT: domain_fit(scholarship, profile),
        Criterion.RECOGNITION: RECOGNITION_BY_PROVIDER[scholarship.provider_kind],
        Criterion.VALUE: cover_value(scholarship),
        Criterion.FEASIBILITY: feasibility,
    }
    result = relevance_score(OfferKind.SCHOLARSHIP, subscores)
    result.reasons.extend(notes)
    return result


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
