"""Interface web : une page de chat + une petite API.

    GET  /                  la page de chat
    POST /api/ask           {question, top_k} -> réponse + sources
    GET  /api/documents     documents indexés
    GET  /api/health        état du service (mode : extraits ou llm)
    GET  /documents/{nom}   ouvre un document source (uniquement ceux qui sont indexés)
"""
from __future__ import annotations

import os
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import answer_question, build_index, llm_from_env

STATIC = Path(__file__).with_name("static")
DEFAULT_DOCS = Path(__file__).resolve().parents[2] / "docs_demo"


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    top_k: int = Field(4, ge=1, le=8)


def create_app(docs_dir: str | Path | None = None, llm=None) -> FastAPI:
    docs_path = Path(docs_dir or os.getenv("RAG_DOCS_DIR") or DEFAULT_DOCS).resolve()
    index = build_index(docs_path)
    llm_backend = llm if llm is not None else llm_from_env()
    known = {c.doc for c in index.chunks}

    app = FastAPI(title="Assistant de documentation technique (démo)")

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/health")
    def health():
        return {"status": "ok", "passages": len(index.chunks), "documents": len(known),
                "mode": "llm" if llm_backend else "extraits"}

    @app.get("/api/documents")
    def documents():
        counts = Counter(c.doc for c in index.chunks)
        kinds = {c.doc: c.kind for c in index.chunks}
        titles = {c.doc: c.doc_title for c in index.chunks}
        return [{"name": n, "title": titles[n], "kind": kinds[n], "passages": counts[n]} for n in sorted(known)]

    @app.post("/api/ask")
    def ask(payload: AskIn):
        return answer_question(index, payload.question.strip(), top_k=payload.top_k, llm=llm_backend).to_dict()

    @app.get("/documents/{name}")
    def open_document(name: str):
        if name not in known:  # liste blanche : impossible de sortir du dossier de documents
            raise HTTPException(status_code=404, detail="Document inconnu")
        return FileResponse(docs_path / name)

    return app


app = create_app()
