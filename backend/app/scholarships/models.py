"""Data models of the scholarships module (mirror of supabase/migrations/0001_scholarships.sql)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, HttpUrl, StringConstraints

CountryCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]
CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
LanguageCode = Annotated[str, StringConstraints(pattern=r"^[a-z]{2}$")]


class StudyLevel(StrEnum):
    LICENCE_1 = "licence_1"
    LICENCE_2 = "licence_2"
    LICENCE_3 = "licence_3"
    MASTER = "master"
    INTEGRATED_MASTER_PHD = "integrated_master_phd"


class ScholarshipType(StrEnum):
    EXCELLENCE = "excellence"
    NEED_BASED = "need_based"
    PARTIAL = "partial"
    MOBILITY = "mobility"
    ASSISTANTSHIP = "assistantship"
    OTHER = "other"


class ProviderKind(StrEnum):
    GOVERNMENT = "government"
    UNIVERSITY = "university"
    FOUNDATION = "foundation"
    INTERNATIONAL_ORG = "international_org"
    COMPANY = "company"
    OTHER = "other"


class OfferStatus(StrEnum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


Cover = Literal["tuition", "stipend", "travel", "insurance", "housing"]


class Scholarship(BaseModel):
    id: UUID
    name: Annotated[str, StringConstraints(min_length=3, max_length=300)]
    provider: Annotated[str, StringConstraints(min_length=2, max_length=200)]
    provider_kind: ProviderKind
    host_countries: list[CountryCode] = Field(default_factory=list)
    levels: list[StudyLevel] = Field(min_length=1)
    domains: list[str] = Field(default_factory=list, description="Empty list = all fields")
    scholarship_type: ScholarshipType
    amount: float | None = Field(default=None, ge=0)
    currency: CurrencyCode | None = None
    covers: list[Cover] = Field(default_factory=list)
    teaching_languages: list[LanguageCode] = Field(default_factory=list)
    eligible_nationalities: list[CountryCode] | None = Field(
        default=None, description="None = every nationality"
    )
    excluded_nationalities: list[CountryCode] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    deadline: AwareDatetime | None = None
    deadline_timezone: str | None = None
    official_url: HttpUrl | None = None
    verified_at: AwareDatetime | None = None
    summary: str | None = Field(default=None, max_length=1200)
    status: OfferStatus = OfferStatus.DRAFT
    is_sample: bool = False


class StudentProfile(BaseModel):
    """What the student declared; only used to filter and score, never stored by these routes."""

    nationality: CountryCode | None = None
    residence_country: CountryCode | None = None
    target_levels: list[StudyLevel] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    languages: list[LanguageCode] = Field(default_factory=list)
    timezone: str = "Africa/Porto-Novo"


class SearchFilters(BaseModel):
    q: Annotated[str, StringConstraints(max_length=200)] | None = None
    host_country: CountryCode | None = None
    level: StudyLevel | None = None
    domain: str | None = None
    all_domains: bool = Field(
        default=False, description="Ignore the profile's domains (default list is filtered on them)"
    )
    scholarship_type: ScholarshipType | None = None
    teaching_language: LanguageCode | None = None
    currency: CurrencyCode | None = None
    min_amount: float | None = Field(default=None, ge=0)
    deadline_before: AwareDatetime | None = None
    open_to_nationality: CountryCode | None = None
    include_closed: bool = False


class SearchRequest(BaseModel):
    profile: StudentProfile | None = None
    filters: SearchFilters = Field(default_factory=SearchFilters)
    sort: Literal["deadline", "amount", "score"] = "deadline"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class ScoreDetail(BaseModel):
    score: int
    accessible: bool
    breakdown: dict[str, float]
    reasons: list[str]


class ScholarshipResult(BaseModel):
    scholarship: Scholarship
    score: ScoreDetail | None = None
    needs_reverification: bool


class SearchResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: list[ScholarshipResult]


class Reminder(BaseModel):
    label: Literal["J-30", "J-7", "J-1"]
    send_at: datetime
