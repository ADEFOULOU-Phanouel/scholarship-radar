import Link from "next/link";

import type { ScholarshipResult } from "@/lib/api";
import {
  amountLabel,
  countryList,
  dayMonth,
  deadlineBadge,
  isFullCover,
  shortDate,
  TYPE_LABELS,
} from "@/lib/format";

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
  const amount = amountLabel(s.amount, s.currency, s.amount_period);
  const institutionDate = s.deadline_kind === "institution";
  const early =
    s.early_deadline && new Date(s.early_deadline).getTime() > now.getTime()
      ? `${s.early_deadline_label ?? "Date anticipée"} : ${shortDate(s.early_deadline)}`
      : null;
  // Notes the score engine attached to an accessible sheet (institution date, unconfirmed dates).
  const notes = score && score.accessible ? score.reasons : [];

  return (
    <article className="result-card">
      <div className="result-head">
        <div className="result-titles">
          <h2 className="result-title">
            <Link href={`/bourses/${s.id}`} className="result-link">
              {s.name}
            </Link>
          </h2>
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
        {result.call_status === "upcoming" && s.opens_at && (
          <li className="chip chip-info">Ouvre le {dayMonth(s.opens_at)}</li>
        )}
        {result.call_status === "expected" && s.deadline ? (
          // Usual yearly date: no countdown, it would look confirmed.
          <li className="chip chip-soon">Date habituelle : {dayMonth(s.deadline)}</li>
        ) : (
          deadline && (
            <li className={`chip chip-${deadline.tone}`}>
              {deadline.label}
              {institutionDate ? " · établissement" : ""}
            </li>
          )
        )}
        {openTo(nationality, s.excluded_nationalities, s.eligible_nationalities) && (
          <li className="chip chip-good">Ouverte aux Béninois</li>
        )}
        <li className="chip">{TYPE_LABELS[s.scholarship_type]}</li>
        {amount && <li className="chip">{amount}</li>}
        {isFullCover(s.covers) && <li className="chip">Couverture complète</li>}
        {s.covers.length > 0 && !s.covers.includes("tuition") && (
          <li className="chip chip-soon">Frais de scolarité non couverts</li>
        )}
        {s.domains.length === 0 && <li className="chip">Tous domaines</li>}
      </ul>

      {(early || notes.length > 0) && (
        <ul className="result-notes">
          {early && <li>{early}</li>}
          {notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}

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
