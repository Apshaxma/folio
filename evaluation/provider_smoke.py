"""Exercise the live local generator on four preselected development cases."""

import json
import tempfile
from pathlib import Path

import httpx

from app.ingestion import Service
from app.llm import answer
from app.retrieval import retrieve
from app.schemas import QuestionRequest
from app.settings import Settings


def run():
    cases = json.loads(Path("evaluation/cases/dev.json").read_text())
    with tempfile.TemporaryDirectory() as root:
        cfg = Settings(data=Path(root), embedding="minilm", ollama_model="qwen2.5:0.5b")
        model = next(
            m
            for m in httpx.get("http://127.0.0.1:11434/api/tags").json()["models"]
            if m["name"] == cfg.ollama_model
        )
        srv = Service(cfg)
        try:
            for p in sorted(Path("data/fieldnotes").glob("*.md")):
                srv.store.register("default", p.name, p.read_bytes())
            while srv.process():
                pass
            results = []
            for idx in [13, 19, 25, 27]:
                c = cases[idx]
                q = QuestionRequest(question=c["question"], provider="ollama", mode="dense")
                a = answer(cfg, q, retrieve(srv, q))
                results.append(
                    {
                        "case": c["id"],
                        "question": q.question,
                        "gold": c["gold"],
                        "response": a.model_dump(),
                    }
                )
            return {"model": cfg.ollama_model, "digest": model["digest"], "cases": results}
        finally:
            srv.close()


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
