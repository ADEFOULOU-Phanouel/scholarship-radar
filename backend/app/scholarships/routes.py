"""HTTP routes of the scholarships module."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID
from zoneinfo import available_timezones

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.scholarships.calendar import reminder_schedule, to_ics
from app.scholarships.eligibility import call_status, needs_reverification
from app.scholarships.models import (
    Reminder,
    ScholarshipResult,
    SearchRequest,
    SearchResponse,
    StudentProfile,
)
from app.scholarships.repository import InMemoryRepository, ScholarshipRepository
from app.scholarships.search import InvalidSearch, score_detail, search

router = APIRouter(prefix="/api/scholarships", tags=["scholarships"])

_repository = InMemoryRepository.from_file()


def get_repository() -> ScholarshipRepository:
    return _repository


def get_now() -> datetime:
    return datetime.now(UTC)


Repo = Annotated[ScholarshipRepository, Depends(get_repository)]
Now = Annotated[datetime, Depends(get_now)]


@router.post("/search", response_model=SearchResponse)
def search_scholarships(request: SearchRequest, repo: Repo, now: Now) -> SearchResponse:
    """List published scholarships, filtered, sorted and scored for the given profile."""
    try:
        return search(request, repo.list_published(), now)
    except InvalidSearch as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _get_or_404(repo: ScholarshipRepository, scholarship_id: UUID):
    scholarship = repo.get_published(scholarship_id)
    if scholarship is None:
        raise HTTPException(status_code=404, detail="Scholarship not found")
    return scholarship


@router.get("/{scholarship_id}", response_model=ScholarshipResult)
def get_scholarship(scholarship_id: UUID, repo: Repo, now: Now) -> ScholarshipResult:
    scholarship = _get_or_404(repo, scholarship_id)
    return ScholarshipResult(
        scholarship=scholarship,
        needs_reverification=needs_reverification(scholarship, now),
        call_status=call_status(scholarship, now),
    )


@router.post("/{scholarship_id}/evaluate", response_model=ScholarshipResult)
def evaluate_scholarship(
    scholarship_id: UUID, profile: StudentProfile, repo: Repo, now: Now
) -> ScholarshipResult:
    """One sheet with its score, points per criterion and condition checks for ``profile``.

    A POST because the profile is personal data: it must not end up in URLs and logs.
    """
    scholarship = _get_or_404(repo, scholarship_id)
    return ScholarshipResult(
        scholarship=scholarship,
        score=score_detail(scholarship, profile, now),
        needs_reverification=needs_reverification(scholarship, now),
        call_status=call_status(scholarship, now),
    )


@router.get("/{scholarship_id}/reminders", response_model=list[Reminder])
def get_reminders(
    scholarship_id: UUID,
    repo: Repo,
    now: Now,
    timezone: Annotated[str, Query(max_length=64)] = "Africa/Porto-Novo",
) -> list[Reminder]:
    """When the J-30, J-7 and J-1 reminders will be sent to a student in ``timezone``."""
    if timezone not in available_timezones():
        raise HTTPException(status_code=422, detail="Unknown time zone")
    scholarship = _get_or_404(repo, scholarship_id)
    if scholarship.deadline is None:
        return []
    return reminder_schedule(scholarship.deadline, timezone, now)


@router.get("/{scholarship_id}/calendar.ics")
def get_calendar(scholarship_id: UUID, repo: Repo, now: Now) -> Response:
    scholarship = _get_or_404(repo, scholarship_id)
    if scholarship.deadline is None:
        raise HTTPException(status_code=404, detail="This scholarship has no deadline")
    return Response(
        content=to_ics(scholarship, now),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="bourse-{scholarship_id}.ics"'},
    )
