"""Score preregistered source sentences from the workshop collection."""

import argparse
import json
import math
import statistics
import tempfile
from pathlib import Path
from typing import TypedDict

from app.ingestion import Service
from app.llm import answer
from app.retrieval import retrieve
from app.schemas import QuestionRequest
from app.settings import Settings
from scripts.models import MODELS

ROOT = Path(__file__).parent / "independent"
MODES = ("dense", "hybrid", "reranked")


class CitedSentence(TypedDict):
    quote: str
    sources: list[str | None]
    bound: bool


def score(srv, case, mode):
    q = QuestionRequest(question=case["question"], mode=mode, top_k=3)
    result = retrieve(srv, q)
    response = answer(srv.cfg, q, result)
    gold = {(v["name"], v["quote"]) for v in case["required"]}
    hits = {h.id: h for h in result.evidence}
    ranks = [
        i
        for i, h in enumerate(result.evidence, 1)
        if any(name == h.name and quote in h.text for name, quote in gold)
    ]
    # Each gold sentence occupies its own single-chunk document in this collection.
    claims: list[CitedSentence] = [
        {
            "quote": f.text,
            "sources": [hits[c].name if c in hits else None for c in f.citations],
            "bound": bool(f.citations)
            and all(c in hits and f.text in hits[c].text for c in f.citations),
        }
        for f in response.facts + response.inferences
    ]
    selected = {(name, f["quote"]) for f in claims for name in f["sources"]}
    correct = (
        bool(claims) and selected == gold and all(f["bound"] for f in claims)
        if gold
        else response.status == "abstained"
    )
    return dict(
        question=q.question,
        status=response.status,
        claims=claims,
        correct=correct,
        retrieved=[h.name for h in result.evidence],
        ranks=ranks,
        recall=len(ranks) / len(gold) if gold else None,
        ndcg=sum(1 / math.log2(i + 1) for i in ranks)
        / sum(1 / math.log2(i + 1) for i in range(1, len(gold) + 1))
        if gold
        else None,
        retrieval_ms=result.retrieval_ms,
    )


def run(cfg):
    cases = json.loads((ROOT / "cases.json").read_text())
    service = Service(cfg)
    rows: dict[str, list] = {m: [] for m in MODES}
    try:
        for p in sorted((ROOT / "documents").glob("*.md")):
            service.store.register("default", p.name, p.read_bytes())
        while service.process():
            pass
        docs = service.store.documents("default")
        assert len(docs) == 8 and all(d["status"] == "ready" and d["chunks"] == 1 for d in docs)
        for mode in MODES:
            retrieve(service, QuestionRequest(question="Workshop catalogue", mode=mode))
        for i, case in enumerate(cases):
            for mode in MODES[i % 3 :] + MODES[: i % 3]:
                rows[mode].append(score(service, case, mode))
    finally:
        service.close()
    summary = {}
    for mode, results in rows.items():
        known = [r for r in results if r["recall"] is not None]
        unknown = [r for r in results if r["recall"] is None]
        summary[mode] = dict(
            recall=statistics.mean(r["recall"] for r in known),
            ndcg=statistics.mean(r["ndcg"] for r in known),
            correct=sum(r["correct"] for r in results),
            unknown_abstained=sum(r["correct"] for r in unknown),
            relevant_excerpts=sum(len(r["ranks"]) for r in known),
            mean_ms=statistics.mean(r["retrieval_ms"] for r in results),
        )
    return dict(
        split="independent-workshop",
        embedding=cfg.embedding,
        reranker=cfg.reranker,
        models=MODELS if cfg.embedding == "minilm" else {},
        summary=summary,
        cases=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--semantic", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        config = Settings(
            data=Path(tmp),
            embedding="minilm" if args.semantic else "offline",
            reranker="cross-encoder" if args.semantic else "lexical",
        )
        args.output.write_text(json.dumps(run(config), indent=2) + "\n")
