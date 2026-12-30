import type { StudentProfile } from "./api";

/**
 * Demonstration profile, used until accounts exist (lot 1, Supabase).
 * It drives the default filters and the relevance score.
 */
export const DEMO_PROFILE: StudentProfile = {
  nationality: "BJ",
  residence_country: "BJ",
  target_levels: ["master"],
  domains: ["informatique-ia"],
  languages: ["fr"],
  prior_degree_years: 3,
  timezone: "Africa/Porto-Novo",
};
