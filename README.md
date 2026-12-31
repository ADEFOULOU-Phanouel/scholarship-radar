# Scholarship Radar

[![CI](https://github.com/ADEFOULOU-Phanouel/scholarship-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/ADEFOULOU-Phanouel/scholarship-radar/actions/workflows/ci.yml)

**FR** · Plateforme web qui repère et suit les **bourses d'études**, les **certifications** (gratuites ou payantes) et les **opportunités rémunérées**, dans tous les domaines, pour la rentrée 2027. Chaque offre reçoit un **score de pertinence sur 100**, expliqué critère par critère.

**EN** · Web platform that tracks **scholarships**, **certifications** (free or paid) and **paid opportunities** across every field of study. Each offer gets a **0–100 relevance score**, broken down criterion by criterion.

> Statut : en construction — lot 1 en cours. Déjà prêts et testés : le score de pertinence, l'API du module Bourses, le schéma de base de données avec ses règles d'accès et la page Explorer du site. Voir la [feuille de route](docs/ROADMAP.md).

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
supabase/   Migrations SQL (PostgreSQL) et tests des règles d'accès
docs/       Cahier des charges, feuille de route, audits
```

Base de données, comptes et stockage : Supabase (PostgreSQL). Le schéma du module Bourses (`supabase/migrations/0001_scholarships.sql`) protège chaque table par des règles d'accès : un étudiant ne voit que ses candidatures et ses documents, un contributeur propose des fiches, seul l'administrateur publie, et aucune fiche n'est publiée sans lien officiel ni date de vérification.

## API du module Bourses

| Route | Rôle |
| --- | --- |
| `POST /api/scholarships/search` | Recherche, filtres (pays, niveau, domaine, type de bourse, langue, montant, date limite, « ouverte à ma nationalité »), tri (date limite, montant, score) et score de chaque fiche pour le profil envoyé |
| `GET /api/scholarships/{id}` | Fiche détaillée, avec l'indicateur « à revérifier » après 30 jours |
| `POST /api/scholarships/{id}/evaluate` | Une fiche avec son score critère par critère et ses conditions cochées pour le profil envoyé (POST : le profil ne passe pas dans l'URL) |
| `GET /api/scholarships/{id}/reminders?timezone=…` | Dates des rappels J-30, J-7 et J-1 dans le fuseau de l'étudiant |
| `GET /api/scholarships/{id}/calendar.ics` | Export de la date limite vers Google Agenda ou un autre calendrier |
| `POST /api/score` | Calcul direct du score à partir des sous-scores |

L'API sert de **vraies bourses** (`backend/app/scholarships/data/scholarships.json`), chacune vérifiée sur sa page officielle : lien `official_url` et date `verified_at` obligatoires. Les fiches fictives ne servent plus qu'aux tests (`backend/tests/fixtures/`). La lecture dans Supabase est la prochaine étape.

Chaque fiche décrit ses dates et conditions avec précision :

- **date limite** de l'étudiant ou de l'établissement (`deadline_kind`), date anticipée ou conseillée, date d'ouverture, et dates « habituelles » quand l'édition n'est pas encore annoncée (`dates_confirmed`) ;
- **conditions vérifiées pour chaque profil** : nationalité, pays de résidence, niveau, domaine, durée du diplôme exigé, âge maximum, niveau de langue (CECRL) ; chacune est « remplie », « non remplie » ou « à vérifier » ;
- **montant** avec sa période (par mois, par an, au total).

## Score de pertinence

| Critère (points sur 100) | Bourses | Certifications | Opportunités |
| --- | --- | --- | --- |
| Accessibilité | 35 | 10 | 30 |
| Adéquation au profil | 25 | 25 | 25 |
| Reconnaissance (normes) | 15 | 30 | 15 |
| Valeur | 15 | 20 | 20 |
| Faisabilité | 10 | 15 | 10 |

Une condition éliminatoire non remplie (nationalité exclue, niveau non proposé, date limite passée) donne toujours 0. Code : [`backend/app/scoring.py`](backend/app/scoring.py) et [`backend/app/scholarships/eligibility.py`](backend/app/scholarships/eligibility.py).

Le score a été audité : aucun écart entre types de bourses ni entre domaines d'études ; la pénalité de langue d'enseignement a été divisée par deux après audit, et les limites restantes sont décrites dans [docs/score-audit.md](docs/score-audit.md).

## Démarrer en local

Avec Docker :

```bash
cp .env.example .env
docker compose up --build
```

- Site : http://localhost:3000 (page Explorer : http://localhost:3000/explorer)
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
cd backend && pytest                          # 59 tests : score, recherche, rappels, calendrier
cd frontend && npm run lint && npm run build && npm run typecheck

# Base de données (PostgreSQL 16 local)
psql -f supabase/tests/auth_stub.sql
psql -f supabase/migrations/0001_scholarships.sql
psql -f supabase/tests/rls_test.sql           # règles d'accès par rôle
```

Les mêmes vérifications tournent sur GitHub Actions à chaque envoi de code. Les prompts utilisés pour vérifier chaque module sont adaptés de deux fiches de méthode (application web et modèle d'IA).

## Auteur

Phanouël Mahutin ADEFOULOU — étudiant en Intelligence Artificielle et Applications, IFRI, Université d'Abomey-Calavi (Bénin).

## Licence

[MIT](LICENSE)
