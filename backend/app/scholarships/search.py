"""Search, filters (F02) and sorting (F03) of published scholarships."""

from __future__ import annotations

import unicodedata
from datetime import datetime

from app.scholarships.eligibility import (
    call_status,
    condition_checks,
    nationality_allowed,
    needs_reverification,
    score_scholarship,
)
from app.scholarships.models import (
    Scholarship,
    ScholarshipResult,
    ScoreDetail,
    SearchFilters,
    SearchRequest,
    SearchResponse,
    StudentProfile,
)


class InvalidSearch(ValueError):
    """A combination of search parameters that cannot be answered."""


def _normalise(text: str) -> str:
    # "Bénin" and "benin" must match: lower case, accents removed.
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _matches(
    s: Scholarship, f: SearchFilters, profile: StudentProfile | None, now: datetime
) -> bool:
    if not f.include_closed and s.deadline is not None and s.deadline <= now:
        return False
    if f.q:
        haystack = _normalise(" ".join(filter(None, [s.name, s.provider, s.summary])))
        if not all(word in haystack for word in _normalise(f.q).split()):
            return False
    if f.host_country and f.host_country not in s.host_countries:
        return False
    if f.level and f.level not in s.levels:
        return False
    if f.scholarship_type and s.scholarship_type != f.scholarship_type:
        return False
    if (
        f.teaching_language
        and s.teaching_languages
        and f.teaching_language not in s.teaching_languages
    ):
        return False
    if f.min_amount is not None:
        if s.amount is None or s.currency != f.currency or s.amount < f.min_amount:
            return False
    if f.deadline_before and (s.deadline is None or s.deadline > f.deadline_before):
        return False
    if f.open_to_nationality and nationality_allowed(s, f.open_to_nationality) is False:
        return False
    # Domaines : filtre explicite, sinon ceux du profil.
    # Une bourse « tous domaines » passe toujours.
    wanted = (
        [f.domain] if f.domain else ([] if f.all_domains or profile is None else profile.domains)
    )
    if wanted and s.domains and not set(wanted) & set(s.domains):
        return False
    return True


def search(
    request: SearchRequest, scholarships: list[Scholarship], now: datetime
) -> SearchResponse:
    f, profile = request.filters, request.profile
    if f.min_amount is not None and f.currency is None:
        raise InvalidSearch(
            "min_amount requires currency: amounts in different currencies are not compared"
        )
    if request.sort == "amount" and f.currency is None:
        raise InvalidSearch("sort=amount requires filters.currency")
    if request.sort == "score" and profile is None:
        raise InvalidSearch("sort=score requires a profile")

    results = []
    for s in scholarships:
        if not _matches(s, f, profile, now):
            continue
        score = score_detail(s, profile, now) if profile is not None else None
        results.append(
            ScholarshipResult(
                scholarship=s,
                score=score,
                needs_reverification=needs_reverification(s, now),
                call_status=call_status(s, now),
            )
        )

    far_future = datetime.max.replace(tzinfo=now.tzinfo)
    if request.sort == "deadline":
        results.sort(key=lambda r: (r.scholarship.deadline or far_future, r.scholarship.name))
    elif request.sort == "amount":
        results = [r for r in results if r.scholarship.currency == f.currency]
        results.sort(key=lambda r: (-(r.scholarship.amount or 0), r.scholarship.name))
    else:
        results.sort(key=lambda r: (-r.score.score, r.scholarship.deadline or far_future))

    start = (request.page - 1) * request.page_size
    return SearchResponse(
        total=len(results),
        page=request.page,
        page_size=request.page_size,
        results=results[start : start + request.page_size],
    )


def score_detail(scholarship: Scholarship, profile: StudentProfile, now: datetime) -> ScoreDetail:
    """Score, points per criterion, reasons and condition checks of one sheet for one profile."""
    r = score_scholarship(scholarship, profile, now)
    return ScoreDetail(
        score=r.score,
        accessible=r.accessible,
        breakdown={c.value: v for c, v in r.breakdown.items()},
        reasons=r.reasons,
        checks=condition_checks(scholarship, profile, now),
    )
