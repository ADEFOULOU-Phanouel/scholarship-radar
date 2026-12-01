# Cahier des charges — résumé

Version complète : document de travail de l'auteur (mis à jour le 1er décembre 2026).

## Objectif

Une plateforme web qui repère, trie et suit, pour la rentrée 2027 :

- les **bourses d'études** de la L1 au master, dans tous les domaines, et pas seulement les bourses d'excellence (critères sociaux, partielles, mobilité, assistanats rémunérés) ;
- les **certifications**, gratuites ou payantes, en informatique, en langages de programmation, dans les autres filières et en langues ;
- les **opportunités rémunérées** (freelance, compétitions, programmes et stages rémunérés), classées par zone du monde.

Chaque utilisateur choisit ses domaines d'études ; le site lui montre d'abord les offres qui y correspondent.

## Objectifs mesurables

1. 150 bourses vérifiées sur au moins 10 domaines avant le 31 janvier 2027, puis 100 certifications et 50 opportunités avant le 14 mars 2027.
2. Rappels à J-30, J-7 et J-1 avant chaque date limite.
3. Un nouvel inscrit trouve une offre adaptée en moins de 2 minutes.
4. Veille manuelle réduite à moins de 30 minutes par semaine.

## Principes

- **Source officielle uniquement** : aucune fiche publiée sans lien officiel ni date de vérification.
- **Score de pertinence** sur 100, calculé sur 5 critères publics et détaillé sur chaque fiche ; une condition éliminatoire donne 0.
- **Pas d'arnaque** : aucune offre demandant un paiement pour s'inscrire.
- **Données personnelles** : chaque étudiant ne voit que ses propres données, supprimables à tout moment.
- **IA encadrée** : l'assistant répond seulement à partir des fiches vérifiées et des pages d'aide, cite ses sources et dit quand il ne sait pas.

## Exigences principales

| Réf. | Module | Exigence |
| --- | --- | --- |
| F01–F11 | Bourses | Fiches, recherche et filtres, tri, éligibilité, alertes, suivi des candidatures, calendrier, collecte, validation, documents, tableau de bord |
| F14–F18 | Certifications | Fiches par famille, filtres gratuit/payant, suivi, lien avec les bourses, alertes de gratuité temporaire |
| F19–F24 | Opportunités | Fiches par zone, pays acceptés et moyens de paiement, alertes de compétitions, règles de travail étudiant, signalement d'arnaque |
| F25–F35 | Site web | Accueil, accueil en 3 étapes, tableau de bord, Explorer, fiches à badges, favoris, comparateur, partage WhatsApp, carte du monde, mode sombre, FR/EN |
| F36–F41 | Personnalisation | Formulaires de préférences, quiz d'orientation, assistant IA de navigation et de recherche, recommandation des modules, garde-fous |
| F42 | Score | Score de pertinence 0–100 détaillé par critère |
| F43–F47 | Portfolio | Réalisations prouvées, points et badges, page publique, export CV, classement optionnel |

## Exigences non fonctionnelles

- Liste affichée en moins de 3 secondes en 3G ; consultable hors connexion.
- Score Lighthouse d'au moins 90 en performance et en accessibilité sur téléphone ; accessibilité WCAG niveau AA.
- Moins de 10 € par mois d'hébergement en version 1.
- Conformité à la loi béninoise sur les données personnelles (à vérifier auprès de l'APDP).

La planification par lots est dans la [feuille de route](ROADMAP.md).
