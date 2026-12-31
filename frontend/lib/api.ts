// Client for the FastAPI backend (see backend/app/scholarships/models.py for the source of truth).

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export type StudyLevel = "licence_1" | "licence_2" | "licence_3" | "master" | "integrated_master_phd";

export type ScholarshipType =
  | "excellence"
  | "need_based"
  | "partial"
  | "mobility"
  | "assistantship"
  | "other";

export type Cover = "tuition" | "stipend" | "travel" | "insurance" | "housing";

export type CefrLevel = "A1" | "A2" | "B1" | "B2" | "C1" | "C2";

export type CallStatus = "open" | "upcoming" | "expected" | "closed";

export interface LanguageRequirement {
  language: string;
  min_level: CefrLevel;
  accepted_tests: string[];
}

export interface ConditionCheck {
  label: string;
  status: "met" | "not_met" | "unknown";
}

export interface Scholarship {
  id: string;
  name: string;
  provider: string;
  provider_kind: string;
  host_countries: string[];
  levels: StudyLevel[];
  domains: string[];
  scholarship_type: ScholarshipType;
  amount: number | null;
  currency: string | null;
  amount_period: "month" | "year" | "total" | null;
  covers: Cover[];
  teaching_languages: string[];
  eligible_nationalities: string[] | null;
  excluded_nationalities: string[];
  eligible_residence_countries: string[] | null;
  max_age: number | null;
  min_prior_degree_years: number | null;
  language_requirements: LanguageRequirement[];
  required_documents: string[];
  /** Date only, "YYYY-MM-DD". */
  opens_at: string | null;
  deadline: string | null;
  /** "institution": the host institution's date; the student's own date is earlier. */
  deadline_kind: "student" | "institution";
  deadline_timezone: string | null;
  early_deadline: string | null;
  early_deadline_label: string | null;
  /** false: usual yearly dates, this edition is not announced yet. */
  dates_confirmed: boolean;
  official_url: string | null;
  verified_at: string | null;
  summary: string | null;
  is_sample: boolean;
}

export interface ScoreDetail {
  score: number;
  accessible: boolean;
  breakdown: Record<string, number>;
  reasons: string[];
  checks: ConditionCheck[];
}

export interface ScholarshipResult {
  scholarship: Scholarship;
  score: ScoreDetail | null;
  needs_reverification: boolean;
  call_status: CallStatus;
}

export interface StudentProfile {
  nationality?: string;
  residence_country?: string;
  target_levels?: StudyLevel[];
  domains?: string[];
  languages?: string[];
  language_levels?: Record<string, CefrLevel>;
  /** "YYYY-MM-DD" */
  birth_date?: string;
  /** Length in years of the degree held when the studies start (licence = 3). */
  prior_degree_years?: number;
  timezone?: string;
}

export interface SearchFilters {
  q?: string;
  level?: StudyLevel;
  domain?: string;
  all_domains?: boolean;
  scholarship_type?: ScholarshipType;
  open_to_nationality?: string;
  include_closed?: boolean;
}

export interface SearchRequest {
  profile?: StudentProfile;
  filters?: SearchFilters;
  sort?: "deadline" | "amount" | "score";
  page?: number;
  page_size?: number;
}

export interface SearchResponse {
  total: number;
  page: number;
  page_size: number;
  results: ScholarshipResult[];
}

export interface Reminder {
  label: "J-30" | "J-7" | "J-1";
  send_at: string;
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit, failure: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("Impossible de joindre le serveur. Vérifiez votre connexion.");
  }
  if (!response.ok) {
    throw new ApiError(`${failure} (erreur ${response.status}).`, response.status);
  }
  return (await response.json()) as T;
}

/** One sheet with its score and condition checks for the profile (POST: the profile stays out of URLs). */
export function evaluateScholarship(
  id: string,
  profile: StudentProfile,
  signal?: AbortSignal,
): Promise<ScholarshipResult> {
  return request(
    `/api/scholarships/${encodeURIComponent(id)}/evaluate`,
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(profile), signal },
    "Impossible de charger cette bourse",
  );
}

export function getReminders(id: string, timeZone: string, signal?: AbortSignal): Promise<Reminder[]> {
  const query = new URLSearchParams({ timezone: timeZone });
  return request(
    `/api/scholarships/${encodeURIComponent(id)}/reminders?${query}`,
    { signal },
    "Impossible de charger les rappels",
  );
}

export function calendarUrl(id: string): string {
  return `${API_URL}/api/scholarships/${encodeURIComponent(id)}/calendar.ics`;
}

export function searchScholarships(request_: SearchRequest, signal?: AbortSignal): Promise<SearchResponse> {
  return request(
    "/api/scholarships/search",
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request_), signal },
    "La recherche a échoué",
  );
}
