"""Lecture des documents : Word, PDF, Markdown (wiki), images (OCR).

Chaque lecteur renvoie une liste de `Section` : un morceau de texte avec son titre.
Découper par section (et non au hasard) garde ensemble ce qui va ensemble, par exemple
les étapes d'une procédure.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

SUPPORTED = {".docx", ".pdf", ".md", ".txt", ".png", ".jpg", ".jpeg"}
FOOTER_PREFIX = "DOCUMENT FICTIF"


@dataclass
class Section:
    doc: str                 # nom du fichier
    doc_title: str           # titre lisible du document
    title: str               # titre de la section
    text: str
    kind: str                # docx | pdf | md | image
    page: int | None = None  # numéro de page (PDF)


# --------------------------------------------------------------------------
# Word
# --------------------------------------------------------------------------


def load_docx(path: Path) -> list[Section]:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    document = Document(str(path))
    doc_title = path.stem
    sections: list[Section] = []
    current_title = "Introduction"
    buffer: list[str] = []

    def flush() -> None:
        text = "\n".join(line for line in buffer if line.strip()).strip()
        if text:
            sections.append(Section(path.name, doc_title, current_title, text, "docx"))
        buffer.clear()

    for child in document.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            par = Paragraph(child, document)
            text = par.text.strip()
            if not text:
                continue
            style = par.style.name if par.style is not None else ""
            if style == "Title":
                doc_title = text
            elif style.startswith("Heading"):
                flush()
                current_title = text
            elif style.startswith("List"):
                buffer.append(f"- {text}")
            elif text.startswith(FOOTER_PREFIX):
                continue
            else:
                buffer.append(text)
        elif tag == "tbl":
            table = Table(child, document)
            rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
            if not rows:
                continue
            header, body = rows[0], rows[1:]
            for row in body:
                # « Colonne : valeur ; Colonne : valeur » garde le sens de chaque cellule.
                buffer.append(" ; ".join(f"{h} : {v}" for h, v in zip(header, row) if v))
    flush()
    return sections


# --------------------------------------------------------------------------
# PDF
# --------------------------------------------------------------------------


def _is_heading(line: str) -> bool:
    """Titre = ligne courte, presque toute en majuscules (convention du corpus)."""
    letters = [c for c in line if c.isalpha()]
    if len(letters) < 4 or len(line) > 70:
        return False
    upper = sum(1 for c in letters if c.isupper())
    return upper / len(letters) >= 0.8


def _sentence_case(line: str) -> str:
    """« 2. NIVEAUX D'ALARME » -> « 2. Niveaux d'alarme » (le numéro est conservé)."""
    m = re.match(r"^(\d+(?:\.\d+)*\.?\s*)(.*)$", line)
    prefix, rest = (m.group(1), m.group(2)) if m else ("", line)
    return prefix + rest.capitalize()


_TABLE_ROW = re.compile(r"\S\s{2,}\S")


def _table_lines(rows: list[list[str]]) -> list[str]:
    """Transforme un tableau en phrases « Colonne : valeur ; Colonne : valeur » (garde le sens de chaque cellule)."""
    header, body = rows[0], rows[1:]
    out = []
    for row in body:
        if len(row) == len(header):
            out.append(" ; ".join(f"{h} : {v}" for h, v in zip(header, row)))
        else:
            out.append(" | ".join(row))
    return out


def load_pdf(path: Path) -> list[Section]:
    """Lit un PDF en conservant les paragraphes (lignes recollées) et les tableaux (cellules par colonne)."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    sections: list[Section] = []
    doc_title = path.stem
    title_found = False
    current_title = "Introduction"
    current_page = 1
    buffer: list[str] = []
    paragraph: list[str] = []
    table: list[list[str]] = []

    def end_paragraph() -> None:
        if paragraph:
            buffer.append(" ".join(paragraph))
            paragraph.clear()

    def end_table() -> None:
        if table:
            buffer.extend(_table_lines(table))
            table.clear()

    def flush() -> None:
        end_paragraph()
        end_table()
        text = "\n".join(buffer).strip()
        if text:
            sections.append(Section(path.name, doc_title, current_title, text, "pdf", current_page))
        buffer.clear()

    for page_no, page in enumerate(reader.pages, 1):
        raw = page.extract_text(extraction_mode="layout") or ""
        for line in (ln.strip() for ln in raw.splitlines()):
            if not line:
                end_paragraph()
                continue
            if line.startswith(FOOTER_PREFIX) or re.fullmatch(r"Page \d+", line):
                continue
            if not title_found:
                doc_title, title_found = line, True
                continue
            if _TABLE_ROW.search(line):
                end_paragraph()
                table.append(re.split(r"\s{2,}", line))
                continue
            end_table()
            if _is_heading(line):
                flush()
                current_title, current_page = _sentence_case(line), page_no
                continue
            if not buffer and not paragraph:
                current_page = page_no
            if line.startswith("- "):
                end_paragraph()
            paragraph.append(line)
    flush()
    return sections


# --------------------------------------------------------------------------
# Markdown (wiki) et texte brut
# --------------------------------------------------------------------------


def load_markdown(path: Path) -> list[Section]:
    sections: list[Section] = []
    doc_title = path.stem
    current_title = "Introduction"
    buffer: list[str] = []

    def flush() -> None:
        text = "\n".join(buffer).strip()
        if text:
            sections.append(Section(path.name, doc_title, current_title, text, "md"))
        buffer.clear()

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            doc_title = stripped[2:].strip()
        elif stripped.startswith("#"):
            flush()
            current_title = stripped.lstrip("#").strip()
        elif stripped and not stripped.startswith(f"_{FOOTER_PREFIX}"):
            buffer.append(stripped)
    flush()
    return sections


def load_text(path: Path) -> list[Section]:
    text = path.read_text(encoding="utf-8").strip()
    return [Section(path.name, path.stem, "Texte", text, "md")] if text else []


# --------------------------------------------------------------------------
# Images (OCR)
# --------------------------------------------------------------------------


def _configure_tesseract():
    """Renvoie pytesseract configuré. Variable TESSERACT_CMD, ou chemin d'installation habituel sous Windows."""
    import pytesseract

    cmd = os.getenv("TESSERACT_CMD")
    if not cmd and os.name == "nt":
        default = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        if default.exists():
            cmd = str(default)
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    return pytesseract


def ocr_available() -> bool:
    """Vrai si Tesseract est installé avec les données de langue française."""
    try:
        return "fra" in _configure_tesseract().get_languages(config="")
    except Exception:
        return False


def load_image(path: Path) -> list[Section]:
    """Lit le texte d'une photo (plaque signalétique, étiquette...) avec Tesseract."""
    try:
        from PIL import Image

        text = _configure_tesseract().image_to_string(Image.open(path), lang="fra").strip()
    except Exception as exc:  # OCR indisponible : on le signale sans faire planter l'indexation
        log.warning("OCR impossible pour %s : %s (Tesseract et les données « fra » sont nécessaires, voir README)",
                    path.name, exc)
        return []
    lines = [ln.strip(" °") for ln in text.splitlines() if ln.strip()]
    if not lines:
        return []
    return [Section(path.name, lines[0], "Texte lu sur la photo (OCR)", "\n".join(lines), "image")]


# --------------------------------------------------------------------------


def load_document(path: Path) -> list[Section]:
    ext = path.suffix.lower()
    if ext == ".docx":
        return load_docx(path)
    if ext == ".pdf":
        return load_pdf(path)
    if ext == ".md":
        return load_markdown(path)
    if ext == ".txt":
        return load_text(path)
    if ext in {".png", ".jpg", ".jpeg"}:
        return load_image(path)
    raise ValueError(f"Format non géré : {ext}")


def load_folder(folder: Path) -> list[Section]:
    sections: list[Section] = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() in SUPPORTED and path.is_file():
            try:
                sections.extend(load_document(path))
            except Exception as exc:
                log.warning("Fichier ignoré (%s) : %s", path.name, exc)
    return sections
