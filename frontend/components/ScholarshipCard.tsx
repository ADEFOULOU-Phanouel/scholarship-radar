import type { ScholarshipResult } from "@/lib/api";
import { countryList, deadlineBadge, isFullCover, shortDate, TYPE_LABELS } from "@/lib/format";

function openTo(nationality: string, excluded: string[], eligible: string[] | null): boolean {
  if (excluded.includes(nationality)) return false;
  return eligible === null || eligible.includes(nationality);
}

export default function ScholarshipCard({
  result,
  now,
  nationality,
}: {
  result: ScholarshipResult;
  now: Date;
  nationality: string;
}) {
  const s = result.scholarship;
  const deadline = deadlineBadge(s.deadline, now);
  const score = result.score;
  const countries = countryList(s.host_countries);

  return (
    <article className="result-card">
      <div className="result-head">
        <div className="result-titles">
          <h2 className="result-title">{s.name}</h2>
          <p className="result-meta">
            {s.provider}
            {countries ? ` · ${countries}` : ""}
          </p>
        </div>
        {score && score.accessible && (
          <span className="score-ring" aria-label={`Score de pertinence ${score.score} sur 100`}>
            {score.score}
          </span>
        )}
      </div>

      {score && !score.accessible && (
        <p className="not-accessible">Non accessible : {score.reasons.join(", ").toLowerCase()}</p>
      )}

      <ul className="chips" aria-label="Caractéristiques">
        {deadline && <li className={`chip chip-${deadline.tone}`}>{deadline.label}</li>}
        {openTo(nationality, s.excluded_nationalities, s.eligible_nationalities) && (
          <li className="chip chip-good">Ouverte aux Béninois</li>
        )}
        <li className="chip">{TYPE_LABELS[s.scholarship_type]}</li>
        {isFullCover(s.covers) && <li className="chip">Couverture complète</li>}
        {s.domains.length === 0 && <li className="chip">Tous domaines</li>}
      </ul>

      <div className="result-foot">
        <span className="sample-note">
          {[s.is_sample ? "Exemple fictif" : null, s.verified_at ? `vérifiée le ${shortDate(s.verified_at)}` : null]
            .filter(Boolean)
            .join(" · ")}
        </span>
        {s.official_url && (
          <a className="official-link" href={s.official_url} target="_blank" rel="noopener noreferrer">
            Site officiel
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M7 17L17 7M9 7h8v8" />
            </svg>
          </a>
        )}
      </div>
    </article>
  );
}
