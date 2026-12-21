"""ragdoc : petit moteur de questions-réponses sur de la documentation technique."""
from __future__ import annotations

import json
from pathlib import Path

from .answer import Answer, answer_question, llm_from_env
from .chunking import make_chunks
from .index import HybridIndex
from .loaders import load_folder

__all__ = ["build_index", "answer_question", "llm_from_env", "Answer", "HybridIndex"]

SYNONYMS_PATH = Path(__file__).with_name("synonyms.json")


def load_synonyms(path: Path = SYNONYMS_PATH) -> dict[str, list[str]]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def build_index(docs_dir: str | Path, use_synonyms: bool = True) -> HybridIndex:
    sections = load_folder(Path(docs_dir))
    chunks = make_chunks(sections)
    return HybridIndex(chunks, load_synonyms() if use_synonyms else {})
