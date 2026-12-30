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
  covers: Cover[];
  teaching_languages: string[];
  eligible_nationalities: string[] | null;
  excluded_nationalities: string[];
  required_documents: string[];
  deadline: string | null;
  deadline_timezone: string | null;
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
}

export interface ScholarshipResult {
  scholarship: Scholarship;
  score: ScoreDetail | null;
  needs_reverification: boolean;
}

export interface StudentProfile {
  nationality?: string;
  residence_country?: string;
  target_levels?: StudyLevel[];
  domains?: string[];
  languages?: string[];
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

export class ApiError extends Error {}

export async function searchScholarships(
  request: SearchRequest,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/scholarships/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("Impossible de joindre le serveur. Vérifiez votre connexion.");
  }
  if (!response.ok) {
    throw new ApiError(`La recherche a échoué (erreur ${response.status}).`);
  }
  return (await response.json()) as SearchResponse;
}
