"""Recherche hybride : BM25 (mots) + TF-IDF de caractères (tolère fautes et variantes).

Chaque passage a deux champs : son CORPS (le texte) et son EN-TÊTE (titre du document + titre de
section). Le corps compte pleinement, l'en-tête compte moins (HEAD_WEIGHT) : sans cela, un
passage très court d'un bon document passerait devant le passage qui contient vraiment la réponse,
simplement parce que son titre ressemble à la question.

Deux moteurs complémentaires, fusionnés par « Reciprocal Rank Fusion » (RRF) :
  * BM25 retrouve les passages qui contiennent les mots de la question, en donnant plus de
    poids aux mots rares (« F7 », « consignation ») qu'aux mots courants.
  * TF-IDF de caractères compare des morceaux de 3 à 5 lettres : « redémarrage » et
    « redémarrer » se ressemblent même si le mot est différent.
RRF ne garde que le RANG de chaque passage dans chaque classement, ce qui évite de devoir
comparer des scores qui n'ont pas la même échelle.

Limite assumée : aucun des deux ne comprend le sens. Pour cela il faudrait des « embeddings »
(représentations numériques du sens), non utilisés ici (voir README).
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .chunking import Chunk
from .textutils import normalize, tokens


class BM25:
    def __init__(self, docs_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs_tokens]
        self.dl = [len(d) for d in docs_tokens]
        self.n = len(docs_tokens)
        self.avgdl = (sum(self.dl) / self.n) if self.n else 0.0
        df: Counter = Counter()
        for d in docs_tokens:
            df.update(set(d))
        self.idf = {t: math.log(1 + (self.n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.max_idf = math.log(1 + (self.n + 0.5) / 0.5)  # idf d'un mot absent de tout le corpus

    def idf_of(self, term: str) -> float:
        return self.idf.get(term, self.max_idf)

    def scores(self, query_terms: list[str]) -> list[float]:
        out = [0.0] * self.n
        for term in set(query_terms):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(term, 0)
                if f:
                    denom = f + self.k1 * (1 - self.b + self.b * self.dl[i] / self.avgdl)
                    out[i] += idf * f * (self.k1 + 1) / denom
        return out


@dataclass
class Hit:
    chunk: Chunk
    score: float        # score de fusion RRF
    bm25: float
    similarity: float   # similarité TF-IDF de caractères (0 à 1)


@dataclass
class SearchResult:
    hits: list[Hit]
    confidence: float   # part (pondérée) des mots de la question retrouvés dans les meilleurs passages
    query_terms: list[str]
    expanded_terms: list[str] | None = None   # mots de la question + équivalents du lexique métier


def _contains_sequence(haystack: list[str], needle: list[str]) -> bool:
    n = len(needle)
    return n > 0 and any(haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


HEAD_WEIGHT = 0.5  # poids de l'en-tête (titres) par rapport au corps du passage


class HybridIndex:
    def __init__(self, chunks: list[Chunk], synonyms: dict[str, list[str]] | None = None, rrf_k: int = 60):
        self.chunks = chunks
        self.rrf_k = rrf_k
        self.synonyms = {k: v for k, v in (synonyms or {}).items() if not k.startswith("_")}
        body_tokens = [tokens(c.text) for c in chunks]
        head_tokens = [tokens(c.head_text) for c in chunks]
        self.doc_tokens = [b + h for b, h in zip(body_tokens, head_tokens)]  # pour la « confiance »
        self.bm25_body = BM25(body_tokens)
        self.bm25_head = BM25(head_tokens)
        self.bm25 = BM25(self.doc_tokens)  # sert aux statistiques de rareté des mots (idf)
        self.vec_body = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True,
                                        preprocessor=normalize)
        self.mat_body = self.vec_body.fit_transform([c.text for c in chunks])
        self.vec_head = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True,
                                        preprocessor=normalize)
        self.mat_head = self.vec_head.fit_transform([c.head_text for c in chunks])

    # -- enrichissement de la question avec un petit lexique métier -----------------
    def expand(self, query: str) -> tuple[list[str], dict[str, set[str]], list[str]]:
        """Ajoute des termes équivalents (« local informatique » -> « salle serveur »)."""
        base = tokens(query)
        q_all = tokens(query, drop_stopwords=False)
        alternatives: dict[str, set[str]] = {}
        extra_text: list[str] = []
        terms = list(base)
        for phrase, expansions in self.synonyms.items():
            if _contains_sequence(q_all, tokens(phrase, drop_stopwords=False)):
                exp_tokens = [t for e in expansions for t in tokens(e)]
                terms.extend(exp_tokens)
                extra_text.extend(expansions)
                for t in tokens(phrase):
                    alternatives.setdefault(t, set()).update(exp_tokens)
        return terms, alternatives, extra_text

    def search(self, query: str, k: int = 5) -> SearchResult:
        if not self.chunks:
            return SearchResult([], 0.0, [])
        terms, alternatives, extra_text = self.expand(query)
        bm = np.array(self.bm25_body.scores(terms)) + HEAD_WEIGHT * np.array(self.bm25_head.scores(terms))
        q_text = " ".join([query] + extra_text)
        sims = ((self.mat_body @ self.vec_body.transform([q_text]).T).toarray().ravel()
                + HEAD_WEIGHT * (self.mat_head @ self.vec_head.transform([q_text]).T).toarray().ravel())

        fused = np.zeros(len(self.chunks))
        for scores in (bm, sims):
            for rank, idx in enumerate(np.argsort(-scores)):
                if scores[idx] > 0:
                    fused[idx] += 1.0 / (self.rrf_k + rank + 1)

        order = [int(i) for i in np.argsort(-fused)[:k] if fused[i] > 0]
        hits = [Hit(self.chunks[i], float(fused[i]), float(bm[i]), float(sims[i])) for i in order]

        # Confiance : les mots importants de la question sont-ils présents dans les meilleurs passages ?
        top_tokens: set[str] = set()
        for i in order[:3]:
            top_tokens.update(self.doc_tokens[i])
        original = list(dict.fromkeys(tokens(query)))
        total = sum(self.bm25.idf_of(t) for t in original)
        covered = sum(
            self.bm25.idf_of(t) for t in original
            if t in top_tokens or (alternatives.get(t, set()) & top_tokens)
        )
        confidence = covered / total if total else 0.0
        return SearchResult(hits, confidence, original, list(dict.fromkeys(terms)))
