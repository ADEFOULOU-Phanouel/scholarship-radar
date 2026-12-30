"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";

import ScholarshipCard from "@/components/ScholarshipCard";
import { ApiError, searchScholarships, type SearchRequest, type SearchResponse } from "@/lib/api";
import { DOMAIN_LABELS, LEVEL_LABELS } from "@/lib/format";
import { DEMO_PROFILE } from "@/lib/profile";

type Module = "bourses" | "certifications" | "opportunites";
type Sort = "score" | "deadline";

const NATIONALITY = DEMO_PROFILE.nationality ?? "BJ";
const LEVEL = DEMO_PROFILE.target_levels?.[0] ?? "master";
const DOMAIN = DEMO_PROFILE.domains?.[0] ?? "informatique-ia";

export default function ExplorerView() {
  const params = useSearchParams();
  const [module, setModule] = useState<Module>("bourses");
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [debouncedQuery, setDebouncedQuery] = useState(query);
  const [openToMe, setOpenToMe] = useState(true);
  const [myLevel, setMyLevel] = useState(true);
  const [myDomain, setMyDomain] = useState(true);
  const [sort, setSort] = useState<Sort>("score");
  // Last answer received, tagged with the request it answers: "loading" is derived from it.
  const [outcome, setOutcome] = useState<{ key: string; data?: SearchResponse; error?: string } | null>(null);
  const [now] = useState(() => new Date());
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const id = setTimeout(() => setDebouncedQuery(query.trim()), 300);
    return () => clearTimeout(id);
  }, [query]);

  const request = useMemo<SearchRequest>(
    () => ({
      profile: DEMO_PROFILE,
      sort,
      page_size: 50,
      filters: {
        q: debouncedQuery || undefined,
        open_to_nationality: openToMe ? NATIONALITY : undefined,
        level: myLevel ? LEVEL : undefined,
        all_domains: !myDomain,
      },
    }),
    [debouncedQuery, openToMe, myLevel, myDomain, sort],
  );

  const requestKey = `${JSON.stringify(request)}#${attempt}`;

  useEffect(() => {
    if (module !== "bourses") return;
    const controller = new AbortController();
    searchScholarships(request, controller.signal)
      .then((response) => setOutcome({ key: requestKey, data: response }))
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === "AbortError") return;
        setOutcome({
          key: requestKey,
          error: e instanceof ApiError ? e.message : "Une erreur inattendue est survenue.",
        });
      });
    return () => controller.abort();
  }, [request, module, requestKey]);

  const loading = outcome?.key !== requestKey;
  const data = outcome?.data ?? null;
  const error = loading ? null : (outcome?.error ?? null);

  const filters = [
    { label: "Ouverte aux Béninois", active: openToMe, toggle: () => setOpenToMe((v) => !v) },
    { label: LEVEL_LABELS[LEVEL], active: myLevel, toggle: () => setMyLevel((v) => !v) },
    { label: DOMAIN_LABELS[DOMAIN] ?? DOMAIN, active: myDomain, toggle: () => setMyDomain((v) => !v) },
  ];

  const total = data?.total ?? 0;

  return (
    <>
      <header className="explorer-head">
        <h1 className="screen-title">Explorer</h1>

        <div className="tabs" role="tablist" aria-label="Modules">
          {(
            [
              ["bourses", "Bourses"],
              ["certifications", "Certifications"],
              ["opportunites", "Opportunités"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              role="tab"
              id={`tab-${id}`}
              aria-selected={module === id}
              aria-controls="explorer-panel"
              className="tab"
              onClick={() => setModule(id)}
            >
              {label}
            </button>
          ))}
        </div>

        {module === "bourses" && (
          <>
            <div className="search-row">
              <label htmlFor="explorer-q" className="sr-only">
                Rechercher une bourse
              </label>
              <input
                id="explorer-q"
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Rechercher une bourse"
                autoComplete="off"
              />
            </div>

            <div className="filter-chips" role="group" aria-label="Filtres">
              {filters.map((f) => (
                <button
                  key={f.label}
                  type="button"
                  className="filter-chip"
                  aria-pressed={f.active}
                  onClick={f.toggle}
                >
                  {f.label}
                  {f.active && <span aria-hidden="true"> ✕</span>}
                </button>
              ))}
            </div>

            <div className="results-bar">
              <span aria-live="polite">
                {loading ? "Recherche…" : `${total} bourse${total > 1 ? "s" : ""} pour votre profil`}
              </span>
              <label className="sort">
                Trier :
                <select value={sort} onChange={(e) => setSort(e.target.value as Sort)}>
                  <option value="score">score</option>
                  <option value="deadline">date limite</option>
                </select>
              </label>
            </div>
          </>
        )}
      </header>

      <section id="explorer-panel" role="tabpanel" aria-labelledby={`tab-${module}`} className="results">
        {module !== "bourses" ? (
          <div className="empty-state">
            <h2>Bientôt disponible</h2>
            <p>
              Les {module === "certifications" ? "certifications" : "opportunités rémunérées"} arrivent dans une
              prochaine version. Les bourses sont déjà consultables.
            </p>
          </div>
        ) : error ? (
          <div className="empty-state" role="alert">
            <h2>La recherche n&apos;a pas abouti</h2>
            <p>{error}</p>
            <button type="button" className="button-secondary" onClick={() => setAttempt((n) => n + 1)}>
              Réessayer
            </button>
          </div>
        ) : loading && !data ? (
          <div className="skeletons" aria-hidden="true">
            <div className="skeleton" />
            <div className="skeleton" />
            <div className="skeleton" />
          </div>
        ) : data && data.results.length === 0 ? (
          <div className="empty-state">
            <h2>Aucune bourse trouvée</h2>
            <p>Retirez un filtre ou essayez un autre mot-clé.</p>
          </div>
        ) : (
          data?.results.map((r) => (
            <ScholarshipCard key={r.scholarship.id} result={r} now={now} nationality={NATIONALITY} />
          ))
        )}
        <p className="profile-note">
          Scores calculés pour un profil de démonstration : nationalité béninoise, licence de 3 ans, master visé,
          informatique et IA, français. Dates vérifiées sur les sites officiels ; confirmez toujours avant de
          candidater.
        </p>
      </section>
    </>
  );
}
