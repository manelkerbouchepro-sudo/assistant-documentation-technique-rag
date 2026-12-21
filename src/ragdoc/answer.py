"""Construction de la réponse : mode extractif (sans LLM) ou mode LLM (optionnel)."""
from __future__ import annotations

import logging
import os
import re
from dataclasses import asdict, dataclass

from .index import HybridIndex
from .textutils import tokens

log = logging.getLogger(__name__)

# « Confiance » = part (pondérée) des mots de la question retrouvés dans les meilleurs passages.
# Trois états, car un simple oui/non refusait à tort des questions bien comprises (voir README) :
#   confiance >= CONFIDENT_FROM          -> "trouvee"   : réponse affichée normalement
#   ABSTAIN_BELOW <= confiance < ...     -> "incertaine": passage affiché avec un avertissement
#   confiance < ABSTAIN_BELOW            -> "aucune"    : pas de réponse
CONFIDENT_FROM = 0.5
ABSTAIN_BELOW = 0.25
MIN_TERMS_FOR_CONFIDENCE = 2  # une question d'un seul mot utile (« quel est son numéro ? ») n'est jamais « sûre »

SYSTEM_PROMPT = (
    "Tu es un assistant de documentation technique pour des équipes de maintenance de bâtiment. "
    "Réponds UNIQUEMENT à partir des extraits fournis. Cite les extraits utilisés avec leur numéro "
    "entre crochets, par exemple [1]. Si les extraits ne contiennent pas la réponse, dis-le "
    "clairement et ne devine pas. Réponds en français, de façon brève et concrète. Pour les sujets "
    "de sécurité (électricité, gaz, incendie), rappelle de suivre la procédure officielle et de "
    "contacter une personne habilitée."
)


@dataclass
class Source:
    n: int
    doc: str
    doc_title: str
    section: str
    page: int | None
    kind: str
    text: str
    score: float


@dataclass
class Answer:
    question: str
    text: str
    mode: str            # "extraits" | "llm" | "aucune"
    confidence: float
    abstained: bool      # vrai seulement si status == "aucune"
    sources: list[Source]
    status: str = "trouvee"   # "trouvee" | "incertaine" | "aucune"

    def to_dict(self) -> dict:
        return asdict(self)


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÉÈÀÂÊÎÔÛÇ0-9])")


def _units(text: str) -> list[str]:
    """Découpe un passage en unités de réponse : une ligne (puce, étape, ligne de tableau) ou une phrase."""
    units: list[str] = []
    for line in (ln.strip() for ln in text.splitlines() if ln.strip()):
        if line.startswith("- ") or " ; " in line or re.match(r"^\d+\.\s", line):
            units.append(line)
        else:
            units.extend(part.strip() for part in _SENTENCE_SPLIT.split(line) if part.strip())
    return units


def best_snippet(text: str, query_terms: list[str], idf=None, head_terms: set[str] | None = None,
                 max_units: int = 3) -> str:
    """Garde l'unité qui répond le mieux à la question, plus ses voisines si elles sont aussi pertinentes.

    Chaque mot de la question pèse selon sa rareté (idf) : « débit » compte plus que « pompe ».
    Les mots déjà présents dans le titre du passage (le sujet) pèsent moins : ils ne permettent
    pas de choisir la bonne ligne, c'est le reste de la question (l'attribut demandé) qui le fait.
    """
    units = _units(text)
    if len(units) <= 1:
        return "\n".join(units)
    base = idf or (lambda _t: 1.0)
    head_terms = head_terms or set()
    weight = lambda t: base(t) * (0.3 if t in head_terms else 1.0)
    wanted = set(query_terms)
    scores = [sum(weight(t) for t in wanted & set(tokens(u))) for u in units]
    numbered = [i for i, u in enumerate(units) if re.match(r"^\d+\.\s", u)]
    if len(numbered) >= 3:                    # procédure en étapes : on la montre en entier, dans l'ordre
        first = max(0, numbered[0] - 1) if numbered[0] > 0 else 0
        return "\n".join(units[first:first + 9])
    if max(scores) <= 0:                      # la question ne porte que sur le titre : on montre toute la section
        return "\n".join(units[:max_units])
    best = max(range(len(units)), key=lambda i: (scores[i], -i))
    start = end = best
    if units[best].rstrip().endswith(":"):  # « Les étapes sont : » -> on garde la liste qui suit
        return "\n".join(units[start:min(len(units), best + 9)])
    useful = 0.25 * scores[best]              # une voisine n'est gardée que si elle est assez pertinente
    while end - start + 1 < max_units:
        before = scores[start - 1] if start > 0 else 0
        after = scores[end + 1] if end + 1 < len(units) else 0
        if max(before, after) < useful or max(before, after) <= 0:
            break
        if after >= before:
            end += 1
        else:
            start -= 1
    return "\n".join(units[start:end + 1])


class AnthropicLLM:
    """Rédige la réponse avec Claude, à partir des extraits retrouvés (clé API nécessaire)."""

    def __init__(self, client=None, model: str | None = None):
        if client is None:
            import anthropic

            client = anthropic.Anthropic()
        self.client = client
        self.model = model or os.getenv("RAG_MODEL", "claude-sonnet-5-5")

    def generate(self, question: str, sources: list[Source]) -> str:
        excerpts = "\n\n".join(
            f"[{s.n}] ({s.doc_title} > {s.section})\n{s.text}" for s in sources
        )
        user = f"<extraits>\n{excerpts}\n</extraits>\n\nQuestion : {question}"
        response = self.client.messages.create(
            model=self.model, max_tokens=500, system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in response.content if getattr(b, "type", "") == "text").strip()


def llm_from_env():
    """Active le mode LLM seulement si RAG_LLM=anthropic ET une clé API est présente."""
    if os.getenv("RAG_LLM", "").lower() == "anthropic" and os.getenv("ANTHROPIC_API_KEY"):
        return AnthropicLLM()
    return None


def build_sources(index: HybridIndex, result) -> list[Source]:
    """Une source par section. Pour un tableau, toutes les lignes de la section sont réunies."""
    sources: list[Source] = []
    seen: set[tuple] = set()
    for hit in result.hits:
        chunk = hit.chunk
        if chunk.group in seen:
            continue
        seen.add(chunk.group)
        text = chunk.text
        if chunk.is_row:
            text = "\n".join(c.text for c in index.chunks if c.is_row and c.group == chunk.group)
        sources.append(Source(len(sources) + 1, chunk.doc, chunk.doc_title, chunk.section, chunk.page,
                              chunk.kind, text, round(hit.score, 4)))
    return sources


def answer_question(index: HybridIndex, question: str, top_k: int = 4, llm=None) -> Answer:
    result = index.search(question, k=top_k * 3)
    sources = build_sources(index, result)[:top_k]
    raw = result.confidence
    if len(result.query_terms) < MIN_TERMS_FOR_CONFIDENCE:
        raw = min(raw, CONFIDENT_FROM - 0.01)  # trop peu de mots pour être sûr : « à vérifier » au mieux
    confidence = round(raw, 2)

    if not sources or raw < ABSTAIN_BELOW:
        return Answer(
            question,
            "Je n'ai pas trouvé de réponse fiable dans la documentation. Reformulez la question "
            "ou contactez le responsable technique.",
            "aucune", confidence, True, [], "aucune",
        )

    status = "trouvee" if raw >= CONFIDENT_FROM else "incertaine"

    if llm is not None:
        try:
            return Answer(question, llm.generate(question, sources), "llm", confidence, False, sources, status)
        except Exception as exc:  # panne réseau, clé invalide... : on retombe sur le mode extractif
            log.warning("LLM indisponible, retour au mode extraits : %s", exc)

    head = set(tokens(f"{sources[0].doc_title}. {sources[0].section}"))
    snippet = best_snippet(sources[0].text, result.expanded_terms or result.query_terms, index.bm25.idf_of, head,
                           max_units=8 if "\n" in sources[0].text and " ; " in sources[0].text else 3)
    if status == "trouvee":
        text = f"D'après la documentation :\n{snippet} [1]"
    else:
        text = ("Je ne suis pas certain d'avoir trouvé la bonne réponse. Passage le plus proche, "
                f"à vérifier dans le document :\n{snippet} [1]")
    return Answer(question, text, "extraits", confidence, False, sources, status)
