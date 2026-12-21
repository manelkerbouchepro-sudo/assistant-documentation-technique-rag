"""Normalisation du texte français : minuscules, sans accents, mots utiles uniquement.

Pourquoi : « Chaudière », « chaudières » et « CHAUDIERE » doivent donner la même
entrée dans l'index. On reste volontairement simple (pas de bibliothèque de NLP) pour
que chaque étape soit explicable.
"""
from __future__ import annotations

import re
import unicodedata

# Mots très fréquents qui n'aident pas à retrouver un passage (déjà sans accents).
STOPWORDS = set(
    """
    a au aux avec ce ces cet cette ceci cela ca celui celle ceux chez comme comment
    combien dans de des du donc dont d elle elles en entre est et etre ete fait faire
    il ils j je l la le les leur leurs lors ma mais me mes moi mon ne ni nos notre nous
    on ou par pas pour pourquoi quand que quel quelle quelles quels qui quoi s sa sans
    se ses si son sont sous sur ta te tes toi ton tu un une vers vos votre vous y
    apres avant puis plus moins tres peut peuvent doit doivent dois faut faut-il
    dit ya c qu n m t
    quelqu signifie veut dire definition sigle
    """.split()
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalize(text: str) -> str:
    """Minuscules + sans accents. Les apostrophes deviennent des espaces."""
    return strip_accents(text.lower().replace("’", "'").replace("'", " "))


def stem(token: str) -> str:
    """Racinisation légère : on retire seulement la marque du pluriel (s, x)."""
    if len(token) > 3 and token[-1] in "sx":
        return token[:-1]
    return token


def tokens(text: str, drop_stopwords: bool = True) -> list[str]:
    out = []
    for tok in _TOKEN_RE.findall(normalize(text)):
        if drop_stopwords and tok in STOPWORDS:
            continue
        out.append(stem(tok))
    return out
