## Jeu de développement (questions vues pendant la mise au point)

### Sans lexique métier - questions.jsonl

Questions avec réponse dans la documentation :

| Catégorie | N | doc@1 | doc@3 | MRR | faits@3 | réponse correcte | refus à tort | signalée « incertaine » |
|---|---|---|---|---|---|---|---|---|
| direct | 18 | 89 % | 100 % | 0.94 | 100 % | 94 % | 0 % | 0 % |
| tableau | 4 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 0 % |
| image | 3 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 0 % |
| reformulation | 6 | 83 % | 100 % | 0.92 | 67 % | 50 % | 0 % | 50 % |
| TOTAL (avec réponse attendue) | 31 | 90 % | 100 % | 0.95 | 94 % | 87 % | 0 % | 10 % |

Questions SANS réponse dans la documentation (le bon comportement est de ne pas répondre) :

| N | refus net | signalée « incertaine » | réponse présentée comme sûre (faux positif) |
|---|---|---|---|
| 5 | 60 % | 40 % | 0 % |


## Jeu de développement (questions vues pendant la mise au point)

### Avec lexique métier - questions.jsonl

Questions avec réponse dans la documentation :

| Catégorie | N | doc@1 | doc@3 | MRR | faits@3 | réponse correcte | refus à tort | signalée « incertaine » |
|---|---|---|---|---|---|---|---|---|
| direct | 18 | 89 % | 100 % | 0.94 | 100 % | 94 % | 0 % | 0 % |
| tableau | 4 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 0 % |
| image | 3 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 0 % |
| reformulation | 6 | 100 % | 100 % | 1.00 | 83 % | 83 % | 0 % | 0 % |
| TOTAL (avec réponse attendue) | 31 | 94 % | 100 % | 0.97 | 97 % | 94 % | 0 % | 0 % |

Questions SANS réponse dans la documentation (le bon comportement est de ne pas répondre) :

| N | refus net | signalée « incertaine » | réponse présentée comme sûre (faux positif) |
|---|---|---|---|
| 5 | 60 % | 40 % | 0 % |


## Jeu indépendant n°1 (mesuré une première fois avec l'ancienne règle de refus, puis re-mesuré)

### Avec lexique métier - questions_heldout.jsonl

Questions avec réponse dans la documentation :

| Catégorie | N | doc@1 | doc@3 | MRR | faits@3 | réponse correcte | refus à tort | signalée « incertaine » |
|---|---|---|---|---|---|---|---|---|
| direct | 9 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 22 % |
| tableau | 1 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 100 % |
| reformulation | 4 | 100 % | 100 % | 1.00 | 100 % | 75 % | 0 % | 75 % |
| TOTAL (avec réponse attendue) | 14 | 100 % | 100 % | 1.00 | 100 % | 93 % | 0 % | 43 % |

Questions SANS réponse dans la documentation (le bon comportement est de ne pas répondre) :

| N | refus net | signalée « incertaine » | réponse présentée comme sûre (faux positif) |
|---|---|---|---|
| 4 | 25 % | 25 % | 50 % |


## Jeu indépendant n°2 (lancé une seule fois, jamais utilisé pour régler le système)

### Avec lexique métier - questions_heldout2.jsonl

Questions avec réponse dans la documentation :

| Catégorie | N | doc@1 | doc@3 | MRR | faits@3 | réponse correcte | refus à tort | signalée « incertaine » |
|---|---|---|---|---|---|---|---|---|
| direct | 5 | 80 % | 80 % | 0.80 | 100 % | 80 % | 20 % | 0 % |
| tableau | 2 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 0 % |
| image | 1 | 100 % | 100 % | 1.00 | 100 % | 100 % | 0 % | 0 % |
| reformulation | 5 | 80 % | 100 % | 0.90 | 80 % | 60 % | 0 % | 0 % |
| TOTAL (avec réponse attendue) | 13 | 85 % | 92 % | 0.88 | 92 % | 77 % | 8 % | 0 % |

Questions SANS réponse dans la documentation (le bon comportement est de ne pas répondre) :

| N | refus net | signalée « incertaine » | réponse présentée comme sûre (faux positif) |
|---|---|---|---|
| 5 | 20 % | 60 % | 20 % |


