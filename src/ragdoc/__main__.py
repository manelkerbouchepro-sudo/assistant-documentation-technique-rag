"""Ligne de commande :  python -m ragdoc ask "question"   |   python -m ragdoc docs   |   python -m ragdoc serve"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import answer_question, build_index, llm_from_env

DEFAULT_DOCS = Path(os.getenv("RAG_DOCS_DIR", Path(__file__).resolve().parents[2] / "docs_demo"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ragdoc")
    parser.add_argument("--docs", type=Path, default=DEFAULT_DOCS, help="dossier de documents")
    sub = parser.add_subparsers(dest="cmd", required=True)
    ask = sub.add_parser("ask", help="poser une question")
    ask.add_argument("question")
    ask.add_argument("-k", type=int, default=4)
    sub.add_parser("docs", help="lister les passages indexés")
    serve = sub.add_parser("serve", help="lancer l'interface web")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    if args.cmd == "serve":
        import uvicorn

        os.environ["RAG_DOCS_DIR"] = str(args.docs)
        uvicorn.run("ragdoc.app:app", host="127.0.0.1", port=args.port)
        return 0

    index = build_index(args.docs)
    if args.cmd == "docs":
        for c in index.chunks:
            page = f" p.{c.page}" if c.page else ""
            print(f"[{c.id:02d}] {c.doc}{page} > {c.section} ({len(c.text.split())} mots)")
        return 0

    ans = answer_question(index, args.question, top_k=args.k, llm=llm_from_env())
    print(f"Mode : {ans.mode} | confiance : {ans.confidence}\n")
    print(ans.text)
    for s in ans.sources:
        page = f", p.{s.page}" if s.page else ""
        print(f"\n  [{s.n}] {s.doc}{page} > {s.section}  (score {s.score})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
