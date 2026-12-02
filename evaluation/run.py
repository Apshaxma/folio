"""Run one declared configuration per fresh temporary database."""

import argparse
import json
import math
import resource
import statistics
import tempfile
from pathlib import Path
from time import perf_counter

from app.ingestion import Service
from app.llm import answer
from app.retrieval import retrieve
from app.schemas import QuestionRequest
from app.settings import Settings


def measure(cfg, split, k):
    cases = json.loads(Path(f"evaluation/cases/{split}.json").read_text())
    s = Service(cfg)
    started = perf_counter()
    for p in sorted(Path("data/fieldnotes").glob("*.md")):
        s.store.register("default", p.name, p.read_bytes())
    while s.process():
        pass
    docs = s.store.documents("default")
    assert all(d["status"] == "ready" for d in docs), docs
    indexed = perf_counter() - started
    result = {
        "split": split,
        "embedding": cfg.embedding,
        "reranker": cfg.reranker,
        "strategy": cfg.strategy,
        "size": cfg.size,
        "overlap": cfg.overlap,
        "index_seconds": indexed,
        "documents": len(docs),
        "chunks": sum(d["chunks"] for d in docs),
        "database_bytes": s.store.path.stat().st_size,
        "k": k,
        "modes": {},
    }
    for mode in ("dense", "hybrid", "reranked"):
        rows = []
        for c in cases:
            q = QuestionRequest(question=c["question"], mode=mode, top_k=k)
            r = retrieve(s, q)
            a = answer(cfg, q, r)
            gold = c["gold"]
            seen: set[int] = set()
            ranks = []

            def relevant(hit, g):
                return (
                    hit.name == g["name"]
                    and g["answer"].casefold() in hit.text.casefold()
                    and (hit.section == g["section"] or cfg.strategy != "metadata")
                )

            for rank, hit in enumerate(r.evidence, 1):
                new = {i for i, g in enumerate(gold) if relevant(hit, g)} - seen
                if new:
                    ranks.append(rank)
                seen.update(new)
            lookup = {h.id: h for h in r.evidence}
            claims = a.facts + a.inferences
            supported = sum(
                all(f.text in lookup[x].text for x in f.citations if x in lookup)
                and all(x in lookup for x in f.citations)
                and bool(f.citations)
                for f in claims
            )
            covered = sum(
                any(
                    g["answer"].casefold() in f.text.casefold()
                    and any(relevant(lookup[x], g) for x in f.citations if x in lookup)
                    for f in claims
                )
                for g in gold
            )
            correct = (
                (
                    covered == len(gold)
                    and all(
                        any(
                            relevant(lookup[x], g) for x in f.citations if x in lookup for g in gold
                        )
                        for f in claims
                    )
                )
                if gold
                else a.status == "abstained"
            )
            rows.append(
                dict(
                    id=c["id"],
                    status=a.status,
                    retrieved=[(h.name, h.section) for h in r.evidence],
                    answer=a.answer,
                    recall=len(seen) / len(gold) if gold else None,
                    precision=len(ranks) / k if gold else None,
                    mrr=1 / ranks[0] if ranks else (0 if gold else None),
                    ndcg=sum(1 / math.log2(i + 1) for i in ranks)
                    / sum(1 / math.log2(i + 1) for i in range(1, min(k, len(gold)) + 1))
                    if gold
                    else None,
                    correct=int(correct),
                    coverage=covered / len(gold) if gold else None,
                    valid=sum(x in lookup for f in claims for x in f.citations),
                    references=sum(len(f.citations) for f in claims),
                    supported=supported,
                    claims=len(claims),
                    abstention=int(a.status == "abstained") if not gold else None,
                    retrieval_ms=r.retrieval_ms,
                    end_to_end_ms=a.generation_ms + r.retrieval_ms,
                )
            )
        means = {
            key: statistics.mean(row[key] for row in rows if row[key] is not None)
            for key in (
                "recall",
                "precision",
                "mrr",
                "ndcg",
                "correct",
                "coverage",
                "abstention",
                "retrieval_ms",
                "end_to_end_ms",
            )
        }
        for key, n, d in [
            ("citation_validity", "valid", "references"),
            ("quote_support", "supported", "claims"),
        ]:
            denominator = sum(r[d] for r in rows)
            means[key] = sum(r[n] for r in rows) / denominator if denominator else None
        means["unsupported_claim_rate"] = (
            1 - means["quote_support"] if means["quote_support"] is not None else None
        )
        result["modes"][mode] = {"mean": means, "cases": rows}
    result["peak_parent_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    s.close()
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=["dev", "final"])
    p.add_argument("output", type=Path)
    p.add_argument("--semantic", action="store_true")
    p.add_argument(
        "--strategy",
        choices=["fixed", "tokens", "sentence", "metadata"],
        default="metadata",
    )
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        fixed = a.strategy == "fixed"
        cfg = Settings(
            data=Path(folder),
            embedding="minilm" if a.semantic else "offline",
            reranker="cross-encoder" if a.semantic else "lexical",
            strategy=a.strategy,
            size=300 if fixed else 80,
            overlap=50 if fixed else 10,
        )
        result = measure(cfg, a.split, 3)
        a.output.parent.mkdir(exist_ok=True, parents=True)
        a.output.write_text(json.dumps(result, indent=2) + "\n")
