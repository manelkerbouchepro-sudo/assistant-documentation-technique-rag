# Assistant de documentation technique (démo RAG)

Un chat qui répond aux questions des techniciens, opérateurs et ingénieurs d'un bâtiment à partir de
la documentation technique (Word, PDF, pages de wiki, photos), **en citant toujours le document
d'origine**.

> Développé avec l'aide de Claude (Anthropic).
>
> **Démo avec des données fictives.** Le « site Les Tilleuls », ses procédures, ses sociétés et ses
> numéros de téléphone sont inventés (voir `scripts/generate_corpus.py`). Aucune donnée réelle,
> aucune donnée d'un employeur.

![Capture de l'interface : une question sur un ascenseur bloqué, la procédure en étapes et la source citée](docs/capture_chat.png)

## Ce que ça fait

- Lit des **Word, PDF, pages Markdown (wiki) et photos** (lecture du texte par OCR, par exemple une plaque signalétique).
- Découpe les documents par **section** et transforme les **tableaux** en lignes lisibles (« Colonne : valeur »).
- Retrouve les passages utiles par une **recherche hybride** : mots de la question (BM25) + ressemblance des lettres (TF-IDF de caractères), fusionnées par RRF.
- Répond avec les **extraits** trouvés et leurs sources cliquables (document, section, page, photo).
- Indique son **niveau de confiance** sur trois états : réponse trouvée, à vérifier, pas de réponse fiable.
- Mode optionnel : un **modèle de langage** (Claude) rédige la réponse à partir des seuls extraits retrouvés.

## Lancer

Python 3.10 ou plus.

```bash
pip install -e ".[dev]"      # installe le projet et ses dépendances
python -m pytest -q          # 28 tests
python -m ragdoc serve       # interface web sur http://127.0.0.1:8000
python -m ragdoc ask "Quelle est la fréquence de remplacement des filtres F7 ?"
```

(Sous Windows PowerShell, les mêmes commandes fonctionnent telles quelles.)

### Lire les photos (OCR) : installer Tesseract avec le français

L'application fonctionne sans Tesseract, mais **la photo de la plaque de pompe n'est alors pas
indexée** (les 2 tests concernés sont ignorés et les questions sur la pompe P3 restent sans réponse).

| Système | Installation |
|---|---|
| Windows | `winget install -e --id UB-Mannheim.TesseractOCR`, puis ajouter les données françaises (voir ci-dessous) |
| macOS | `brew install tesseract tesseract-lang` |
| Debian / Ubuntu | `sudo apt install tesseract-ocr tesseract-ocr-fra` |

Windows, données françaises : soit cocher « French » dans l'installateur (page *Additional language
data*), soit copier `fra.traineddata` (dépôt `tesseract-ocr/tessdata` sur GitHub) dans
`C:\Program Files\Tesseract-OCR\tessdata`. Vérification :

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --list-langs     # doit afficher « fra »
```

Le programme retrouve tout seul `C:\Program Files\Tesseract-OCR\tesseract.exe`. Pour un autre
emplacement : variable d'environnement `TESSERACT_CMD`.

Pour utiliser ses propres documents : `RAG_DOCS_DIR` (bash : `export RAG_DOCS_DIR=/chemin` ;
PowerShell : `$env:RAG_DOCS_DIR="C:\chemin"`).

### Mode « modèle de langage » (optionnel)

```bash
export ANTHROPIC_API_KEY=...        # votre clé
export RAG_LLM=anthropic
export RAG_MODEL=claude-sonnet-5-5  # facultatif
```

PowerShell : `$env:ANTHROPIC_API_KEY="..."` puis `$env:RAG_LLM="anthropic"`.

Le modèle reçoit uniquement la question et les extraits retrouvés, avec la consigne de ne répondre
qu'à partir de ceux-ci, de citer `[1]`, `[2]`... et de dire quand l'information manque. En cas de
panne de l'API, l'application retombe sur le mode « extraits ».

**Statut :** ce mode est couvert par des tests unitaires avec un faux client (aucun appel réseau).
Il faut le tester avec une vraie clé avant de s'y fier. Les documents envoyés au modèle quittent
votre réseau : à valider avec la confidentialité de vos données.

## Comment ça marche

```
Documents ──► lecture ──► sections ──► passages ──► index (BM25 + caractères)
(docx, pdf,   (tableaux,   (titre +      (≈120 mots,        │
 md, photo)    OCR)         contenu)      1 ligne/tableau)  │
                                                            ▼
Question ──► lexique métier ──► recherche ──► fusion RRF ──► confiance ──► réponse + sources
                                                                          (extraits ou LLM)
```

Choix principaux, et pourquoi :

| Choix | Raison |
|---|---|
| Découpage par section, pas par nombre de caractères | Une procédure en étapes reste entière. |
| Titre du document et de la section comme « en-tête » du passage, pondéré 0,5 | Un passage « Attendre 5 minutes » devient retrouvable, sans qu'un titre ressemblant à la question fasse passer un passage trop court devant le bon. |
| Une ligne de tableau = un passage ; les lignes sœurs sont réaffichées ensemble | « Puissance de la chaudière C1 » trouve la ligne C1, et « quels champs sont obligatoires » montre tout le tableau. |
| BM25 + TF-IDF de caractères + RRF | Deux signaux complémentaires, sans avoir à comparer des scores d'échelles différentes. Aucun téléchargement de modèle, donc exécutable partout. |
| Petit lexique métier (`src/ragdoc/synonyms.json`) | Fait le lien entre « local informatique » et « salle serveur ». |
| Trois états de confiance | Un refus oui/non refusait des questions bien comprises (voir l'évaluation). |
| Réponse « extraits » par défaut | Jamais d'invention : on ne montre que ce qui est écrit dans les documents. |

## Évaluation

Le jeu de questions-réponses est dans `eval/` : 36 questions de développement, puis deux jeux
indépendants. `python eval/run_eval.py --questions eval/questions_heldout2.jsonl --echecs` rejoue une
mesure, `eval/results.md` contient tous les tableaux.

Chaque question indique le ou les documents attendus et les faits que la réponse doit contenir.
Mesures : `doc@1` / `doc@3` (le bon document est-il 1er ou dans les 3 premiers), `MRR`, `faits@3`
(les faits sont-ils dans les 3 premiers passages), `réponse correcte` (les faits sont-ils dans la
réponse affichée), et pour les questions **sans** réponse dans les documents : refus, doute signalé,
ou affirmation à tort.

### Ce que les mesures ont montré, dans l'ordre

1. **Première mesure (36 questions, version de base).** Le bon document était presque toujours
   trouvé (97 % en premier), mais seulement 55 % des réponses affichées contenaient le fait attendu :
   les PDF étaient mal découpés (phrases coupées en deux, tableaux éclatés) et le passage choisi
   n'était pas le bon. Corrections : lecture des PDF par paragraphes et tableaux, passages par ligne
   de tableau, en-têtes pondérés, extrait choisi au niveau de la phrase, procédures affichées en entier.
2. **Jeu indépendant n°1 (18 questions écrites après coup).** La recherche était bonne (100 % des bons
   documents en premier), mais la règle de refus (seuil unique) refusait **6 questions valides sur 14**
   et laissait passer 2 questions sans réponse sur 4. Je l'ai remplacée par trois états
   (trouvée / à vérifier / aucune).
3. **Jeu indépendant n°2 (18 questions, lancé une seule fois, jamais utilisé pour régler quoi que ce soit).**
   C'est le résultat à retenir :

| Questions avec réponse (13) | |
|---|---|
| Bon document dans les 3 premiers | 92 % |
| Faits attendus dans les 3 premiers passages | 92 % |
| Réponse affichée correcte | 77 % |
| Refus à tort | 8 % (1 question) |

| Questions sans réponse dans les documents (5) | |
|---|---|
| Refus net | 20 % (1) |
| Affichées avec « à vérifier » | 60 % (3) |
| Présentées comme sûres, à tort | 20 % (1) |

Le lexique métier a été écrit après avoir vu les échecs du jeu de développement : les chiffres de ce
jeu (94 % de réponses correctes) sont donc **optimistes**. Seuls les jeux indépendants donnent une
idée honnête.

### Limites

- **Échantillon minuscule** : 12 documents, 13 + 5 questions pour le résultat principal. Les
  pourcentages bougent beaucoup avec une question de plus ou de moins. C'est un signal, pas une preuve.
- **Corpus et questions écrits par la même personne** : les questions réelles d'utilisateurs seront
  plus variées et plus difficiles.
- **La recherche ne comprend pas le sens**, seulement les mots et les lettres. « Il fait trop chaud
  dans le local informatique » n'est retrouvé que grâce au lexique métier. Piste : embeddings
  multilingues et re-classement des résultats (non utilisés ici, car les modèles n'étaient pas
  téléchargeables dans l'environnement de développement).
- **La confiance se base sur les mots de la question retrouvés dans les passages** : une question
  sans réponse mais qui reprend des mots du corpus (« contrat du mainteneur d'ascenseurs ») peut être
  présentée comme sûre. Le mode « modèle de langage », qui sait dire « les extraits ne contiennent pas
  la réponse », est le moyen de réduire ce risque, à mesurer sur des questions réelles.
- **Pas de mémoire de conversation** : chaque question est traitée seule. « Quel est son numéro ? » après une question sur l'astreinte ne renvoie à rien. Une question qui ne contient qu'un seul mot utile est toujours présentée comme « à vérifier », jamais comme sûre.
- **Le mode extraits ne rédige rien** : sur « il fait trop chaud, est-ce grave ? », il montre un
  passage, pas une conclusion.
- **OCR** : testé sur une image nette. Des photos réelles (angle, reflets, plaque abîmée) donneront
  de moins bons résultats.

### Ce qu'il faudrait pour une vraie mise en production

Droits d'accès par document et par utilisateur, gestion des versions et suppressions de documents,
indexation incrémentale, journalisation des questions et des retours utilisateurs pour améliorer
l'évaluation, protection contre les consignes cachées dans les documents (injection de prompt),
validation de la confidentialité si un service externe de modèle de langage est utilisé, et surtout :
**sur les sujets de sécurité (électricité, gaz, incendie), l'assistant ne remplace ni la procédure
officielle ni une personne habilitée.**

## Structure

```
src/ragdoc/       loaders.py (lecture)  chunking.py (passages)  index.py (recherche)
                  answer.py (réponse, LLM optionnel)  app.py + static/ (interface web)
                  synonyms.json (lexique métier)  textutils.py (normalisation du français)
docs_demo/        corpus fictif (Word, PDF, wiki, photo)      scripts/generate_corpus.py (le régénère)
eval/             questions + run_eval.py + results.md        tests/ (28 tests pytest)
docs/EXPLICATION.md   expliquer le projet à un public non technique et technique
```

Licence : à choisir par le dépôt qui publie ce code.
