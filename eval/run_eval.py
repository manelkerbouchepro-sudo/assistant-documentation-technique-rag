"""Évalue le moteur sur le jeu de questions-réponses (eval/questions.jsonl).

Mesures (par catégorie de question) :
  * doc@1   : le document attendu est-il le premier résultat ?
  * doc@3   : est-il dans les 3 premiers résultats ?
  * MRR     : 1 / rang du premier bon document (1 = parfait, 0,5 = deuxième...).
  * faits@1 : tous les faits attendus figurent-ils dans le premier passage ?
  * faits@3 : tous les faits attendus figurent-ils dans les 3 premiers passages ?
  * réponse : tous les faits attendus figurent-ils dans le texte de la réponse affichée ?
  * refus à tort / incertaine : parts de questions valides refusées, ou affichées avec un avertissement.
  * hors corpus : le système a-t-il refusé (« aucune »), signalé un doute (« incertaine ») ou affirmé à tort (« trouvée ») ?

Usage : python eval/run_eval.py [--sans-lexique] [--markdown eval/results.md]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ragdoc import answer_question, build_index  # noqa: E402
from ragdoc.textutils import normalize  # noqa: E402


def norm(text: str) -> str:
    return " ".join(normalize(text).split())


def run(use_synonyms: bool, questions: Path, k: int = 5) -> tuple[list[dict], float]:
    index = build_index(ROOT / "docs_demo", use_synonyms=use_synonyms)
    rows = []
    t0 = time.perf_counter()
    for line in questions.read_text(encoding="utf-8").splitlines():
        q = json.loads(line)
        result = index.search(q["question"], k=k)
        ans = answer_question(index, q["question"], top_k=4)
        docs = [h.chunk.doc for h in result.hits]
        expected = set(q["expected_docs"])
        rank = next((i for i, d in enumerate(docs, 1) if d in expected), None)
        top1_text = norm(result.hits[0].chunk.text) if result.hits else ""
        top3_text = norm(" ".join(h.chunk.text for h in result.hits[:3]))
        facts = [[norm(alt) for alt in f.split("|")] for f in q["expected_facts"]]  # « a|b » = a OU b
        has = lambda text: bool(facts) and all(any(alt in text for alt in f) for f in facts)
        rows.append({
            **q,
            "rank": rank,
            "doc1": bool(rank == 1),
            "doc3": bool(rank and rank <= 3),
            "rr": (1 / rank) if rank else 0.0,
            "facts1": has(top1_text),
            "facts3": has(top3_text),
            "answer_ok": has(norm(ans.text)) and not ans.abstained,
            "status": ans.status,
            "abstained": ans.abstained,
            "confidence": ans.confidence,
            "top_doc": docs[0] if docs else None,
        })
    return rows, (time.perf_counter() - t0) / len(rows) * 1000


def summarize(rows: list[dict]) -> dict[str, dict]:
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
        if r["category"] != "hors_corpus":
            by_cat["TOTAL (avec réponse attendue)"].append(r)
    out = {}
    for cat, items in by_cat.items():
        n = len(items)
        if cat == "hors_corpus":
            out[cat] = {
                "n": n,
                "refus": sum(r["status"] == "aucune" for r in items) / n,
                "incertaine": sum(r["status"] == "incertaine" for r in items) / n,
                "faux_confiant": sum(r["status"] == "trouvee" for r in items) / n,
            }
        else:
            out[cat] = {
                "n": n,
                "doc@1": sum(r["doc1"] for r in items) / n,
                "doc@3": sum(r["doc3"] for r in items) / n,
                "MRR": sum(r["rr"] for r in items) / n,
                "faits@3": sum(r["facts3"] for r in items) / n,
                "réponse": sum(r["answer_ok"] for r in items) / n,
                "refus_a_tort": sum(r["status"] == "aucune" for r in items) / n,
                "incertaine": sum(r["status"] == "incertaine" for r in items) / n,
            }
    return out


def render_markdown(summary: dict[str, dict], title: str) -> str:
    pct = lambda v: f"{v * 100:.0f} %"
    lines = [f"### {title}", "", "Questions avec réponse dans la documentation :", "",
             "| Catégorie | N | doc@1 | doc@3 | MRR | faits@3 | réponse correcte | refus à tort | signalée « incertaine » |",
             "|---|---|---|---|---|---|---|---|---|"]
    for cat in ["direct", "tableau", "image", "reformulation", "TOTAL (avec réponse attendue)"]:
        s = summary.get(cat)
        if s:
            lines.append(f"| {cat} | {s['n']} | {pct(s['doc@1'])} | {pct(s['doc@3'])} | {s['MRR']:.2f} | "
                         f"{pct(s['faits@3'])} | {pct(s['réponse'])} | {pct(s['refus_a_tort'])} | {pct(s['incertaine'])} |")
    s = summary.get("hors_corpus")
    if s:
        lines += ["", "Questions SANS réponse dans la documentation (le bon comportement est de ne pas répondre) :", "",
                  "| N | refus net | signalée « incertaine » | réponse présentée comme sûre (faux positif) |", "|---|---|---|---|",
                  f"| {s['n']} | {pct(s['refus'])} | {pct(s['incertaine'])} | {pct(s['faux_confiant'])} |"]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sans-lexique", action="store_true", help="désactive le lexique de synonymes métier")
    parser.add_argument("--markdown", type=Path, help="écrit le tableau dans ce fichier")
    parser.add_argument("--questions", type=Path, default=ROOT / "eval" / "questions.jsonl",
                        help="fichier de questions (défaut : le jeu de développement)")
    parser.add_argument("--echecs", action="store_true", help="liste les questions en échec")
    args = parser.parse_args()

    rows, ms = run(use_synonyms=not args.sans_lexique, questions=args.questions)
    summary = summarize(rows)
    title = ("Sans lexique métier" if args.sans_lexique else "Avec lexique métier") + f" - {args.questions.name}"
    table = render_markdown(summary, title)
    print(table)
    print(f"\nTemps moyen par question : {ms:.1f} ms")
    if args.echecs:
        print("\nQuestions en échec :")
        for r in rows:
            if r["category"] == "hors_corpus":
                if r["status"] != "aucune":
                    print(f"  {r['id']} [hors corpus, état {r['status']}] {r['question']}  (confiance {r['confidence']}, top: {r['top_doc']})")
            elif not r["answer_ok"]:
                print(f"  {r['id']} [{r['category']}] {r['question']}  (rang du bon doc: {r['rank']}, top: {r['top_doc']}, "
                      f"confiance {r['confidence']}, abstention: {r['abstained']})")
    if args.markdown:
        args.markdown.write_text(table + f"\n\nTemps moyen par question : {ms:.1f} ms\n", encoding="utf-8")


if __name__ == "__main__":
    main()
