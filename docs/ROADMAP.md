# Feuille de route

Chaque lot se termine par une version publiée (`v0.1` à `v0.4`). Les références F01 à F47 renvoient au [cahier des charges](cahier-des-charges.md).

## Lot 1 · Version minimale — 7 déc. 2026 au 3 janv. 2027 (`v0.1`)

- [ ] Maquettes et charte graphique
- [x] Page Explorer branchée sur l'API : recherche, filtres, tri, score, états de chargement, d'erreur et vide (F28)
- [x] Page de fiche détaillée : conditions cochées, score critère par critère, calendrier, pièces, export agenda (F29)
- [ ] Accueil du nouvel inscrit en 3 étapes, tableau de bord (F26, F27)
- [ ] Comptes étudiants, profil avec choix des domaines d'études
- [x] Schéma de base de données du module Bourses, règles d'accès par rôle et tests (F01, F06, F09, F10)
- [x] API de recherche, filtres, tri et validation des fiches (F01 à F03, F09)
- [x] Dates et conditions précises : date établissement, date anticipée, ouverture, édition non annoncée, résidence, âge, diplôme, niveau de langue
- [x] 6 vraies bourses de master en IA vérifiées sur les sites officiels (30 décembre 2026)
- [ ] Lecture et écriture des fiches dans Supabase
- [x] Score de pertinence : calcul et tests (F42, `backend/app/scoring.py`)
- [x] Score de pertinence calculé pour chaque bourse selon le profil, audité (docs/score-audit.md)
- [x] Score de pertinence affiché sur les fiches dans le site
- [x] Calcul des rappels J-30, J-7, J-1 dans le fuseau de l'étudiant (F05)
- [ ] Envoi des rappels par e-mail (F05)
- [ ] Formulaires de préférences par module (F36)
- [ ] 50 premières fiches, test par un premier groupe d'étudiants

## Lot 2 · Suivi et calendrier — 4 au 31 janv. 2027 (`v0.2`)

- [x] Export .ics de la date limite avec alarmes (F07)
- [ ] Suivi des candidatures et espace documents dans le site (F06, F10)
- [ ] Modules certifications et opportunités rémunérées en saisie manuelle (F14 à F17, F19 à F21, F24)
- [ ] Favoris, comparateur, suivi visuel, partage, confort (F30 à F32, F35)
- [ ] Quiz d'orientation (F37)
- [ ] 150 bourses vérifiées

## Lot 3 · Collecte automatique — 1er févr. au 14 mars 2027 (`v0.3`)

- [ ] Scripts de collecte quotidiens (GitHub Actions)
- [ ] Extraction des fiches par modèle de langage, file de validation (F08)
- [ ] Évaluation de l'extraction sur 50 pages annotées, résultat publié dans le README
- [ ] Tableau de bord (F11)
- [ ] Assistant IA d'aide à la navigation, avec garde-fous (F38, F41)

## Lot 4 · Ouverture et confort — 15 mars au 30 avr. 2027 (`v0.4`)

- [ ] Ouverture large, rôle contributeur, signalement d'erreurs (F13)
- [ ] Alertes certifications gratuites et compétitions, règles de travail étudiant par pays (F18, F22, F23)
- [ ] Carte du monde, recherche en langage naturel, suggestions de l'assistant (F33, F34, F39)
- [ ] Recommandation des modules par modèle (F40)
- [ ] Portfolio, points, badges, page publique, export CV (F43 à F47)
