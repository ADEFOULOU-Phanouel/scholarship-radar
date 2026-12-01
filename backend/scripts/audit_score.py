"""Bias audit of the scholarship relevance score (prompt IA 5).

Builds a deterministic grid of fictional scholarships and fictional student profiles,
scores every pair, and prints the mean score per group as Markdown tables.
Run from backend/:  python -m scripts.audit_score
"""

from __future__ import annotations

import itertools
import statistics
from collections import defaultdict
from datetime import UTC, datetime
from uuid import uuid4

from app.scholarships.eligibility import score_scholarship
from app.scholarships.models import Scholarship, StudentProfile

NOW = datetime(2026, 12, 1, tzinfo=UTC)
DEADLINE = "2027-03-01T12:00:00+00:00"  # même date limite partout : la faisabilité est neutralisée

DOMAINS = ["informatique-ia", "sante", "agronomie", "lettres-langues", "economie-gestion"]
TYPES = ["excellence", "need_based", "partial", "mobility", "assistantship"]
PROVIDERS = ["government", "university", "foundation", "international_org", "company"]
COVERS = {
    "complète": ["tuition", "stipend", "travel", "insurance", "housing"],
    "frais + allocation": ["tuition", "stipend"],
    "frais seulement": ["tuition"],
    "allocation seulement": ["stipend"],
}
LANGUAGES = {"français": ["fr"], "anglais": ["en"]}
SCOPES = {"domaine précis": "own", "tous domaines": "all"}


def build_offers() -> list[tuple[dict[str, str], Scholarship]]:
    offers = []
    combos = itertools.product(DOMAINS, TYPES, PROVIDERS, COVERS, LANGUAGES, SCOPES)
    for domain, kind, provider, cover, language, scope in combos:
        sheet = Scholarship(
            id=uuid4(),
            name="Bourse fictive d'audit",
            provider="Organisme fictif",
            provider_kind=provider,
            levels=["master"],
            domains=[domain] if SCOPES[scope] == "own" else [],
            scholarship_type=kind,
            covers=COVERS[cover],
            teaching_languages=LANGUAGES[language],
            deadline=DEADLINE,
            official_url="https://example.org/audit",
            verified_at=NOW,
            status="published",
        )
        tags = {
            "Type de bourse": kind,
            "Domaine": domain,
            "Organisme": provider,
            "Couverture": cover,
            "Langue d'enseignement": language,
            "Portée": scope,
        }
        offers.append((tags, sheet))
    return offers


def main() -> None:
    offers = build_offers()
    groups: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for domain in DOMAINS:
        profile = StudentProfile(
            nationality="BJ", target_levels=["master"], domains=[domain], languages=["fr"]
        )
        for tags, sheet in offers:
            # Le profil ne voit que son domaine et les bourses « tous domaines » (liste par défaut).
            if sheet.domains and domain not in sheet.domains:
                continue
            score = score_scholarship(sheet, profile, NOW).score
            for dimension, value in tags.items():
                groups[dimension][value].append(score)

    print(f"Paires évaluées : {sum(len(v) for v in groups['Domaine'].values())}\n")
    for dimension, values in groups.items():
        print(f"### {dimension}\n")
        print("| Groupe | Score moyen | Min | Max |")
        print("| --- | --- | --- | --- |")
        for value, scores in sorted(values.items(), key=lambda kv: -statistics.mean(kv[1])):
            print(f"| {value} | {statistics.mean(scores):.1f} | {min(scores)} | {max(scores)} |")
        print()


if __name__ == "__main__":
    main()
