# Audit du score de pertinence (prompts APP 5 et IA 5)

Audit réalisé le 1er décembre 2026 sur la version 0.1 du score (`backend/app/scoring.py` et `backend/app/scholarships/eligibility.py`).

## 1. Exactitude du calcul (APP 5)

Cinq défauts trouvés et corrigés, chacun couvert par un test de non-régression :

| Défaut | Effet avant correction | Correction |
| --- | --- | --- |
| Arrondi « au pair » de Python | 84,5 donnait 84 au lieu de 85 | Arrondi au demi supérieur |
| Sous-score hors limites envoyé à l'API | Erreur serveur 500 | Validation des entrées : réponse 422 |
| Valeur `true` acceptée comme sous-score | `true` comptait pour 1 | Types stricts, booléens refusés |
| Coût négatif d'une certification | Traité comme gratuit | Refusé |
| Fenêtre de faisabilité nulle | Division par zéro | Refusée |

Les tests du module Bourses ont aussi été vérifiés par mutation : en cassant volontairement l'exclusion de nationalité, le fuseau horaire des rappels ou le masquage des bourses closes, au moins un test échoue à chaque fois.

## 2. Biais (IA 5)

Résultats après correction de la langue d'enseignement. Méthode : 1 200 bourses **fictives** (5 types × 5 domaines × 5 organismes × 4 couvertures × 2 langues × 2 portées), notées pour 5 profils fictifs d'étudiants béninois en master parlant français, soit 6 000 paires. Même date limite partout. Script : `python -m scripts.audit_score` (depuis `backend/`).

| Dimension | Écart entre groupes | Lecture |
| --- | --- | --- |
| Type de bourse (excellence, sociale, partielle, mobilité, assistanat) | 0 point | Aucun biais : le type n'entre pas dans le calcul |
| Domaine d'études | 0 point | Aucun biais entre informatique, santé, agronomie, lettres, gestion |
| Organisme | 6 points (entreprise 78,0 contre 84,0 pour un organisme officiel) | Voulu : critère « reconnaissance selon les normes » |
| Couverture | 9,9 points (complète 88,1 contre allocation seule 78,2) | Voulu : critère « valeur » |
| Langue d'enseignement (étudiant francophone) | 8,8 points (français 86,8 contre anglais 78,0) ; 17,6 points avant correction | Corrigé : pénalité divisée par deux |
| Portée (domaine précis contre tous domaines) | **7,3 points** (88,5 contre 81,2) | **À surveiller** |

## 3. Limites connues et pistes

1. **Langue d'enseignement — corrigé le 1er décembre 2026.** Un programme en anglais perdait 17,5 points pour un étudiant qui n'avait déclaré que le français, ce qui pouvait faire disparaître de bonnes bourses anglophones. Décision du porteur du projet : sous-score passé de 0,5 à 0,75, soit une pénalité de 8,75 points. Un test vérifie cet écart. Piste suivante : demander le niveau d'anglais dans le formulaire de préférences.
2. **Bourses « tous domaines ».** Elles reçoivent 0,7 en adéquation au profil, contre 1 pour une bourse du domaine exact. De grandes bourses d'État ouvertes à toutes les filières passent donc derrière des bourses plus étroites. Piste : 0,85, à mesurer avec les retours des testeurs.
3. **Montant.** Le critère « valeur » regarde ce qui est couvert, pas le montant : une allocation de 300 € et une de 1 200 € valent pareil. Piste : comparer les montants par pays d'accueil quand assez de fiches existent.
4. **Données fictives.** Cet audit ne dit rien de la répartition réelle des bourses ; il faudra le refaire sur les 150 fiches vérifiées du lot 2.
