# Scholarship Radar

[![CI](https://github.com/ADEFOULOU-Phanouel/scholarship-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/ADEFOULOU-Phanouel/scholarship-radar/actions/workflows/ci.yml)

**FR** · Plateforme web qui repère et suit les **bourses d'études**, les **certifications** (gratuites ou payantes) et les **opportunités rémunérées**, dans tous les domaines, pour la rentrée 2027. Chaque offre reçoit un **score de pertinence sur 100**, expliqué critère par critère.

**EN** · Web platform that tracks **scholarships**, **certifications** (free or paid) and **paid opportunities** across every field of study. Each offer gets a **0–100 relevance score**, broken down criterion by criterion.

> Statut : en construction — lot 1 (version minimale) en cours. Voir la [feuille de route](docs/ROADMAP.md).

## Fonctionnalités prévues

| Module | Ce qu'il fait |
| --- | --- |
| Bourses | Excellence, critères sociaux, partielles, mobilité, assistanats ; de la L1 au master ; filtre « ouverte à ma nationalité » |
| Certifications | Informatique, langages de programmation, autres filières, langues ; gratuit, payant ou cours gratuit + certificat payant |
| Opportunités rémunérées | Freelance, compétitions, programmes et stages rémunérés, classés par zone du monde et par pays accepté |
| Score de pertinence | Note sur 100 à partir de 5 critères publics (accessibilité, adéquation au profil, reconnaissance, valeur, faisabilité) |
| Alertes | Rappels à J-30, J-7 et J-1 avant chaque date limite |
| Personnalisation | Formulaire de préférences par module, quiz d'orientation, assistant IA d'aide et de recherche |
| Portfolio | Réalisations prouvées, points et badges, page publique et export CV |

Le cahier des charges complet est résumé dans [docs/cahier-des-charges.md](docs/cahier-des-charges.md).

## Architecture

```
frontend/   Next.js (TypeScript) — site web installable (PWA)
backend/    FastAPI (Python) — API, score de pertinence, collecte et IA
docs/       Cahier des charges, feuille de route
```

Base de données, comptes et stockage : Supabase (PostgreSQL), prévu au lot 1.

## Score de pertinence

| Critère (points sur 100) | Bourses | Certifications | Opportunités |
| --- | --- | --- | --- |
| Accessibilité | 35 | 10 | 30 |
| Adéquation au profil | 25 | 25 | 25 |
| Reconnaissance (normes) | 15 | 30 | 15 |
| Valeur | 15 | 20 | 20 |
| Faisabilité | 10 | 15 | 10 |

Une condition éliminatoire non remplie (nationalité exclue, pays refusé) donne toujours 0. Code : [`backend/app/scoring.py`](backend/app/scoring.py).

## Démarrer en local

Avec Docker :

```bash
cp .env.example .env
docker compose up --build
```

- Site : http://localhost:3000
- API : http://localhost:8000/docs

Sans Docker :

```bash
# API
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload

# Site (autre terminal)
cd frontend
npm install
npm run dev
```

## Tests

```bash
cd backend && pytest        # API et score de pertinence
cd frontend && npm run lint && npm run typecheck && npm run build
```

Les mêmes vérifications tournent sur GitHub Actions à chaque envoi de code.

## Auteur

Phanouël Mahutin ADEFOULOU — étudiant en Intelligence Artificielle et Applications, IFRI, Université d'Abomey-Calavi (Bénin).

## Licence

[MIT](LICENSE)
