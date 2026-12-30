"""Data models of the scholarships module (mirror of supabase/migrations/0001_scholarships.sql)."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    HttpUrl,
    StringConstraints,
    model_validator,
)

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
AmountPeriod = Literal["month", "year", "total"]
CefrLevel = Literal["A1", "A2", "B1", "B2", "C1", "C2"]
CEFR_ORDER: tuple[CefrLevel, ...] = ("A1", "A2", "B1", "B2", "C1", "C2")


class DeadlineKind(StrEnum):
    # The date the student must meet.
    STUDENT = "student"
    # The date the host institution files the application (France Excellence Eiffel):
    # the student's own date is set earlier by each institution.
    INSTITUTION = "institution"


class CallStatus(StrEnum):
    OPEN = "open"
    UPCOMING = "upcoming"  # opens_at is in the future
    EXPECTED = "expected"  # usual yearly dates; this edition is not announced yet
    CLOSED = "closed"


class LanguageRequirement(BaseModel):
    language: LanguageCode
    min_level: CefrLevel
    accepted_tests: list[Annotated[str, StringConstraints(max_length=80)]] = Field(
        default_factory=list, description='e.g. "IELTS Academic 5.5"'
    )


class ConditionCheck(BaseModel):
    """One eligibility condition, checked against the profile."""

    label: str
    status: Literal["met", "not_met", "unknown"]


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
    amount_period: AmountPeriod | None = None
    covers: list[Cover] = Field(default_factory=list)
    teaching_languages: list[LanguageCode] = Field(default_factory=list)
    eligible_nationalities: list[CountryCode] | None = Field(
        default=None, description="None = every nationality"
    )
    excluded_nationalities: list[CountryCode] = Field(default_factory=list)
    eligible_residence_countries: list[CountryCode] | None = Field(
        default=None, description="None = any country of residence"
    )
    max_age: int | None = Field(default=None, ge=15, le=99)
    min_prior_degree_years: int | None = Field(
        default=None, ge=1, le=8, description="Length of the degree required to apply"
    )
    language_requirements: list[LanguageRequirement] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    opens_at: date | None = None
    deadline: AwareDatetime | None = None
    deadline_kind: DeadlineKind = DeadlineKind.STUDENT
    deadline_timezone: str | None = None
    early_deadline: AwareDatetime | None = None
    early_deadline_label: Annotated[str, StringConstraints(max_length=160)] | None = None
    dates_confirmed: bool = Field(
        default=True, description="False = dates of the usual yearly calendar, not announced yet"
    )
    official_url: HttpUrl | None = None
    verified_at: AwareDatetime | None = None
    summary: str | None = Field(default=None, max_length=1200)
    status: OfferStatus = OfferStatus.DRAFT
    is_sample: bool = False

    @model_validator(mode="after")
    def _consistent(self) -> Scholarship:
        if (self.amount is None) != (self.currency is None):
            raise ValueError("amount and currency go together")
        if self.amount is not None and self.amount_period is None:
            raise ValueError("amount_period is required with an amount")
        if self.early_deadline is not None:
            if self.deadline is None or self.early_deadline >= self.deadline:
                raise ValueError("early_deadline must come before deadline")
            if not self.early_deadline_label:
                raise ValueError("early_deadline_label explains what the early date is for")
        if self.opens_at and self.deadline and self.opens_at > self.deadline.date():
            raise ValueError("opens_at must not be after the deadline")
        return self


class StudentProfile(BaseModel):
    """What the student declared; only used to filter and score, never stored by these routes."""

    nationality: CountryCode | None = None
    residence_country: CountryCode | None = None
    target_levels: list[StudyLevel] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    languages: list[LanguageCode] = Field(default_factory=list)
    language_levels: dict[LanguageCode, CefrLevel] = Field(default_factory=dict)
    birth_date: date | None = None
    prior_degree_years: int | None = Field(
        default=None, ge=1, le=8, description="Length of the degree held at the start of studies"
    )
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
    checks: list[ConditionCheck] = Field(default_factory=list)


class ScholarshipResult(BaseModel):
    scholarship: Scholarship
    score: ScoreDetail | None = None
    needs_reverification: bool
    call_status: CallStatus


class SearchResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: list[ScholarshipResult]


class Reminder(BaseModel):
    label: Literal["J-30", "J-7", "J-1"]
    send_at: datetime
