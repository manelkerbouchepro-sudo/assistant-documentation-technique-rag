"""Découpage des sections en passages (« chunks ») de taille raisonnable."""
from __future__ import annotations

from dataclasses import dataclass

from .loaders import Section


@dataclass
class Chunk:
    id: int
    doc: str
    doc_title: str
    section: str
    text: str            # texte affiché à l'utilisateur
    kind: str
    page: int | None = None
    is_row: bool = False   # vrai pour une ligne de tableau

    @property
    def group(self) -> tuple:
        """Identifie la section d'origine (sert à réunir les lignes d'un même tableau)."""
        return (self.doc, self.section, self.page)

    @property
    def head_text(self) -> str:
        """Titre du document + titre de section : le « contexte » du passage."""
        return f"{self.doc_title}. {self.section}"

    @property
    def index_text(self) -> str:
        return f"{self.head_text}. {self.text}"


def split_section(section: Section, max_words: int = 120, overlap: int = 20) -> list[str]:
    """Garde la section entière si elle est courte ; sinon coupe par lignes en gardant un recouvrement."""
    words = section.text.split()
    if len(words) <= max_words:
        return [section.text]
    lines = section.text.splitlines()
    pieces: list[str] = []
    current: list[str] = []
    count = 0
    for line in lines:
        n = len(line.split())
        if current and count + n > max_words:
            pieces.append("\n".join(current))
            # recouvrement : on reprend la dernière ligne pour ne pas couper le sens
            tail = current[-1] if len(current[-1].split()) <= overlap else ""
            current = [tail] if tail else []
            count = len(tail.split())
        current.append(line)
        count += n
    if current:
        pieces.append("\n".join(current))
    return pieces


def is_table_section(section: Section) -> bool:
    """Section composée uniquement de lignes de tableau « Colonne : valeur ; Colonne : valeur »."""
    lines = [ln for ln in section.text.splitlines() if ln.strip()]
    return len(lines) >= 2 and all(" ; " in ln and " : " in ln for ln in lines)


def make_chunks(sections: list[Section], max_words: int = 120, overlap: int = 20) -> list[Chunk]:
    """Découpe en passages. Un tableau donne un passage par ligne : « puissance de la chaudière C1 »
    retrouve alors directement la ligne C1, au lieu de se noyer dans tout le tableau."""
    chunks: list[Chunk] = []
    for section in sections:
        if is_table_section(section):
            for line in section.text.splitlines():
                if line.strip():
                    chunks.append(Chunk(len(chunks), section.doc, section.doc_title, section.title,
                                        line.strip(), section.kind, section.page, is_row=True))
            continue
        for piece in split_section(section, max_words, overlap):
            chunks.append(Chunk(len(chunks), section.doc, section.doc_title, section.title,
                                piece, section.kind, section.page))
    return chunks
