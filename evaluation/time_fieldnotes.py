"""Time a fixed, warmed semantic index with a balanced mode order."""

import json
import math
import statistics
import tempfile
from pathlib import Path

from app.ingestion import Service
from app.retrieval import retrieve
from app.schemas import QuestionRequest
from app.settings import Settings
from scripts.models import MODELS

MODES = ("dense", "hybrid", "reranked")


def measure(data):
    questions = json.loads(Path("evaluation/cases/final.json").read_text())
    srv = Service(Settings(data=data, embedding="minilm", reranker="cross-encoder"))
    times: dict[str, list[float]] = {m: [] for m in MODES}
    try:
        for path in sorted(Path("data/fieldnotes").glob("*.md")):
            srv.store.register("default", path.name, path.read_bytes())
        while srv.process():
            pass
        docs = srv.store.documents("default")
        assert len(docs) == 11 and all(d["status"] == "ready" for d in docs)
        for mode in MODES:
            retrieve(srv, QuestionRequest(question="Field manual catalogue", mode=mode))
        for repetition in range(3):
            for index, case in enumerate(questions):
                start = (repetition + index) % len(MODES)
                for mode in MODES[start:] + MODES[:start]:
                    req = QuestionRequest(question=case["question"], mode=mode, top_k=3)
                    times[mode].append(retrieve(srv, req).retrieval_ms)
    finally:
        srv.close()
    summary = {
        mode: dict(
            n=len(rows),
            mean=statistics.mean(rows),
            p50=statistics.median(rows),
            p95=sorted(rows)[math.ceil(0.95 * len(rows)) - 1],
        )
        for mode, rows in times.items()
    }
    return dict(
        split="final",
        model_revisions=MODELS,
        top_k=3,
        repetitions=3,
        summary_ms=summary,
        observations_ms=times,
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp)), indent=2))
