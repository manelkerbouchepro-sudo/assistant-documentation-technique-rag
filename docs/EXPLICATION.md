# Expliquer le projet

## En 30 secondes, pour quelqu'un qui n'est pas technicien

Dans un bâtiment, les consignes sont dispersées : des documents Word, des PDF, un wiki, des photos
d'équipements. Quand un technicien a une question, il perd du temps à chercher.

Cet assistant fonctionne comme un bibliothécaire très rapide. On lui pose une question en français.
Il retrouve les pages qui parlent du sujet, puis il montre la réponse **avec le document d'où elle vient**,
pour que la personne vérifie. S'il n'est pas sûr, il le dit au lieu d'inventer.

## En 2 minutes, pour un technicien

1. **Lecture des documents.** Word, PDF et wiki sont découpés par section. Les tableaux sont transformés
   en lignes (« Colonne : valeur »). Les photos sont lues par OCR.
2. **Index.** Chaque passage est indexé de deux façons : par les mots (BM25) et par la ressemblance des
   lettres (TF-IDF de caractères). Les deux classements sont fusionnés (RRF).
3. **Réponse.** Le meilleur passage est affiché avec ses sources. En option, un modèle de langage rédige la
   réponse, mais uniquement à partir des extraits retrouvés, avec les numéros de sources.
4. **Confiance.** Trois états : trouvée, à vérifier, pas de réponse fiable.
5. **Mesure.** Un jeu de questions-réponses mesure la recherche et la réponse. Le résultat principal vient
   d'un jeu de questions indépendant, jamais utilisé pour régler le système.

## Le vocabulaire, en une phrase chacun

- **RAG** : retrouver d'abord les passages utiles dans les documents, puis répondre à partir d'eux.
- **Passage (chunk)** : un morceau de document, ici une section ou une ligne de tableau.
- **BM25** : un classement par mots, qui donne plus de poids aux mots rares.
- **Embedding** : une représentation numérique du sens d'un texte. Non utilisée ici.
- **OCR** : lire le texte d'une image.
- **Hallucination** : une réponse inventée qui a l'air plausible. Ici on la limite en ne répondant qu'à partir des extraits.

## Ce qui marche et ce qui ne marche pas

Voir la section « Évaluation » du README, avec les chiffres et leurs limites.
