"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import {
  ApiError,
  calendarUrl,
  evaluateScholarship,
  getReminders,
  type ConditionCheck,
  type Reminder,
  type ScholarshipResult,
} from "@/lib/api";
import {
  amountLabel,
  COVER_LABELS,
  countryList,
  dateTime,
  dayMonth,
  daysLeft,
  hostName,
  LANGUAGE_NAMES,
  PERIOD_WORDS,
  points,
  SCHOLARSHIP_CRITERIA,
  shortDate,
  TYPE_LABELS,
} from "@/lib/format";
import { DEMO_PROFILE } from "@/lib/profile";

const TIME_ZONE = DEMO_PROFILE.timezone ?? "Africa/Porto-Novo";

type Outcome =
  | { key: string; kind: "ok"; result: ScholarshipResult; reminders: Reminder[] }
  | { key: string; kind: "error"; message: string; notFound: boolean };

function CheckIcon({ check, accessible }: { check: ConditionCheck; accessible: boolean }) {
  if (check.status === "met") {
    return (
      <svg className="check-icon check-met" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 12l5 5 9-10" />
      </svg>
    );
  }
  if (check.status === "unknown") {
    return (
      <svg className="check-icon check-unknown" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="9" />
        <path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.5M12 17v.5" />
      </svg>
    );
  }
  // Not met: a closed door when the sheet is not accessible, something to work on otherwise.
  return (
    <svg className={`check-icon ${accessible ? "check-todo" : "check-not-met"}`} viewBox="0 0 24 24" aria-hidden="true">
      {accessible ? (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v6M12 16.5v.5" />
        </>
      ) : (
        <path d="M6 6l12 12M18 6L6 18" />
      )}
    </svg>
  );
}

const STATUS_TEXT = { met: "remplie", not_met: "non remplie", unknown: "à vérifier" } as const;

function eligibilityTitle(accessible: boolean, checks: ConditionCheck[]): string {
  if (!accessible) return "Vous ne pouvez pas candidater";
  const open = checks.filter((c) => c.status !== "met").length;
  if (open === 0) return "Vous remplissez toutes les conditions";
  return `Vous pouvez candidater, ${open} condition${open > 1 ? "s" : ""} à vérifier`;
}

export default function FicheView({ id }: { id: string }) {
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [now] = useState(() => new Date());
  const requestKey = `${id}#${attempt}`;

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      evaluateScholarship(id, DEMO_PROFILE, controller.signal),
      getReminders(id, TIME_ZONE, controller.signal),
    ])
      .then(([result, reminders]) => setOutcome({ key: requestKey, kind: "ok", result, reminders }))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        const notFound = error instanceof ApiError && (error.status === 404 || error.status === 422);
        setOutcome({
          key: requestKey,
          kind: "error",
          notFound,
          message: error instanceof Error ? error.message : "Erreur inconnue.",
        });
      });
    return () => controller.abort();
  }, [id, requestKey]);

  const back = (
    <Link href="/explorer" className="back-link" aria-label="Retour à Explorer">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M15 5l-7 7 7 7" />
      </svg>
      Explorer
    </Link>
  );

  if (!outcome || outcome.key !== requestKey) {
    return (
      <>
        {back}
        <p className="results-bar" role="status">
          Chargement de la fiche…
        </p>
      </>
    );
  }

  if (outcome.kind === "error") {
    return (
      <>
        {back}
        <div className="empty-state" role="alert">
          <h2>{outcome.notFound ? "Bourse introuvable" : "La fiche n'a pas pu être chargée"}</h2>
          <p>
            {outcome.notFound
              ? "Cette bourse n'existe pas ou n'est plus publiée."
              : outcome.message}
          </p>
          {outcome.notFound ? (
            <Link href="/explorer" className="button-secondary button-link">
              Voir les bourses
            </Link>
          ) : (
            <button type="button" className="button-secondary" onClick={() => setAttempt((n) => n + 1)}>
              Réessayer
            </button>
          )}
        </div>
      </>
    );
  }

  const { result, reminders } = outcome;
  const s = result.scholarship;
  const score = result.score;
  const accessible = score?.accessible ?? true;
  const countries = countryList(s.host_countries);
  const amount = amountLabel(s.amount, s.currency, null);
  const languageRequirement = s.language_requirements[0];
  const expected = result.call_status === "expected";
  const closed = result.call_status === "closed";
  const days = s.deadline ? daysLeft(s.deadline, now, TIME_ZONE) : null;
  const notes = score && score.accessible ? score.reasons : [];
  const earlyAhead = s.early_deadline && new Date(s.early_deadline).getTime() > now.getTime();

  return (
    <article className="fiche">
      {back}

      <header className="fiche-head">
        <p className="fiche-provider">
          {s.provider}
          {countries ? ` · ${countries}` : ""}
        </p>
        <h1 className="fiche-title">{s.name}</h1>
        <ul className="chips" aria-label="Caractéristiques">
          <li className="chip">{TYPE_LABELS[s.scholarship_type]}</li>
          {result.call_status === "upcoming" && s.opens_at && (
            <li className="chip chip-info">Ouvre le {dayMonth(s.opens_at)}</li>
          )}
          {expected && <li className="chip chip-soon">Édition pas encore annoncée</li>}
          {closed && <li className="chip chip-closed">Close</li>}
          {s.is_sample && <li className="chip chip-closed">Exemple fictif</li>}
        </ul>
      </header>

      <section className="fact-grid" aria-label="En bref">
        <div className="fact">
          <span className="fact-label">{expected ? "Date habituelle" : "Date limite"}</span>
          <span className={`fact-value${days !== null && days <= 14 && !expected ? " fact-urgent" : ""}`}>
            {s.deadline ? dayMonth(s.deadline) : "Non publiée"}
          </span>
          <span className="fact-sub">
            {s.deadline_kind === "institution"
              ? "date de l'établissement"
              : expected || days === null || closed
                ? "à confirmer"
                : days === 0
                  ? "aujourd'hui"
                  : `dans ${days} jour${days > 1 ? "s" : ""}`}
          </span>
        </div>
        <div className="fact">
          <span className="fact-label">Financement</span>
          <span className="fact-value">{amount ?? (s.covers.includes("tuition") ? "Scolarité" : "—")}</span>
          <span className="fact-sub">
            {[
              amount && s.amount_period ? PERIOD_WORDS[s.amount_period] : null,
              s.covers.includes("tuition") ? "frais couverts" : "frais non couverts",
            ]
              .filter(Boolean)
              .join(" · ")}
          </span>
        </div>
        <div className="fact">
          <span className="fact-label">Langue</span>
          <span className="fact-value">
            {languageRequirement
              ? (LANGUAGE_NAMES[languageRequirement.language] ?? languageRequirement.language)
              : s.teaching_languages.map((l) => LANGUAGE_NAMES[l] ?? l).join(", ") || "—"}
          </span>
          <span className="fact-sub">
            {languageRequirement ? `niveau ${languageRequirement.min_level}` : "d'enseignement"}
          </span>
        </div>
      </section>

      {score && (
        <section
          className={`fiche-card eligibility ${accessible ? "eligibility-open" : "eligibility-closed"}`}
          aria-labelledby="eligibility-title"
        >
          <h2 id="eligibility-title">{eligibilityTitle(accessible, score.checks)}</h2>
          <ul className="check-list">
            {score.checks.map((check) => (
              <li key={check.label}>
                <CheckIcon check={check} accessible={accessible} />
                <span>
                  {check.label}
                  <span className="visually-hidden"> : {STATUS_TEXT[check.status]}</span>
                  {check.status === "unknown" && <span className="check-hint"> · à vérifier</span>}
                </span>
              </li>
            ))}
          </ul>
          {!accessible && <p className="eligibility-reason">{score.reasons.join(" · ")}</p>}
        </section>
      )}

      {score && accessible && (
        <section className="fiche-card" aria-labelledby="score-title">
          <div className="score-head">
            <h2 id="score-title">Pertinence pour vous</h2>
            <span className="score-big">
              {score.score}
              <span> / 100</span>
            </span>
          </div>
          <ul className="criteria">
            {SCHOLARSHIP_CRITERIA.map(({ key, label, weight }) => {
              const value = score.breakdown[key] ?? 0;
              return (
                <li key={key}>
                  <div className="criterion-row">
                    <span>{label}</span>
                    <span className="criterion-points">
                      {points(value)} / {weight}
                    </span>
                  </div>
                  <div
                    className="bar"
                    role="meter"
                    aria-label={label}
                    aria-valuemin={0}
                    aria-valuemax={weight}
                    aria-valuenow={value}
                  >
                    <div className="bar-fill" style={{ width: `${Math.min(100, (value / weight) * 100)}%` }} />
                  </div>
                </li>
              );
            })}
          </ul>
          {notes.length > 0 && (
            <ul className="result-notes">
              {notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          )}
          <p className="fine-print">
            Calculé pour le profil de démonstration. Le type de bourse n&apos;entre jamais dans le calcul.
          </p>
        </section>
      )}

      <section className="fiche-card" aria-labelledby="dates-title">
        <h2 id="dates-title">Calendrier</h2>
        <dl className="date-list">
          {s.opens_at && (
            <>
              <dt>Ouverture</dt>
              <dd>{dayMonth(s.opens_at)}</dd>
            </>
          )}
          {s.early_deadline && earlyAhead && (
            <>
              <dt>{s.early_deadline_label ?? "Date anticipée"}</dt>
              <dd>{dateTime(s.early_deadline, TIME_ZONE)}</dd>
            </>
          )}
          {s.deadline && (
            <>
              <dt>
                {s.deadline_kind === "institution"
                  ? "Dépôt par l'établissement"
                  : expected
                    ? "Clôture habituelle"
                    : "Clôture"}
              </dt>
              <dd>{dateTime(s.deadline, TIME_ZONE)}, heure du Bénin</dd>
            </>
          )}
        </dl>
        {s.deadline_kind === "institution" && (
          <p className="callout">
            Votre propre date limite est fixée plus tôt par l&apos;établissement qui vous admet : demandez-la-lui.
          </p>
        )}
        {reminders.length > 0 && (
          <p className="fine-print">
            Rappels prévus : {reminders.map((r) => `${r.label} le ${shortDate(r.send_at, TIME_ZONE)}`).join(", ")}, à 9 h.
          </p>
        )}
        {s.deadline && !closed && (
          <a className="text-link" href={calendarUrl(s.id)} download>
            Ajouter à mon agenda (.ics)
          </a>
        )}
      </section>

      <section className="fiche-card" aria-labelledby="docs-title">
        <h2 id="docs-title">Pièces demandées</h2>
        {s.required_documents.length > 0 ? (
          <ul className="doc-list">
            {s.required_documents.map((doc) => (
              <li key={doc}>{doc}</li>
            ))}
          </ul>
        ) : (
          <p className="fine-print">La liste n&apos;est pas encore détaillée ici : consultez le site officiel.</p>
        )}
      </section>

      <section className="fiche-card" aria-labelledby="cover-title">
        <h2 id="cover-title">Ce que la bourse finance</h2>
        <ul className="chips">
          {s.covers.map((c) => (
            <li key={c} className="chip">
              {COVER_LABELS[c]}
            </li>
          ))}
          {!s.covers.includes("tuition") && s.covers.length > 0 && (
            <li className="chip chip-soon">Frais de scolarité non couverts</li>
          )}
        </ul>
        {s.summary && <p className="fiche-summary">{s.summary}</p>}
      </section>

      <p className="fiche-source">
        {s.official_url ? `Source : ${hostName(s.official_url)}` : "Source non renseignée"}
        {s.verified_at ? ` · vérifiée le ${shortDate(s.verified_at, TIME_ZONE)}` : ""}
        {result.needs_reverification && " · à revérifier"}
        . Confirmez toujours sur le site officiel avant de candidater.
      </p>

      {s.official_url && (
        <div className="fiche-actions">
          <a className="primary-button" href={s.official_url} target="_blank" rel="noopener noreferrer">
            Site officiel
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M7 17L17 7M9 7h8v8" />
            </svg>
          </a>
        </div>
      )}
    </article>
  );
}
