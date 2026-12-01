![Folio · Document Intelligence](docs/assets/banner.svg)

# Folio

A local document question-answering system that lets you inspect exactly which passage was retrieved, which ranking method selected it, and whether the answerer could support a claim. Upload PDF, DOCX, Markdown or UTF-8 text. The default demo runs without API keys or model downloads.

![Python 3.12](https://img.shields.io/badge/Python-3.12-275675) ![Storage SQLite](https://img.shields.io/badge/storage-SQLite-275675) [![Local checks, 30 tests passed](https://img.shields.io/badge/local_checks-30_tests_passed-28664b)](docs/FINAL_AUDIT.md)

The [GitHub Actions workflow](.github/workflows/check.yml) is ready to run when this branch is published. The [final audit](docs/FINAL_AUDIT.md) records the local checks.

## Try the reading room

From this checkout on Linux with uv installed:

```bash
uv sync --frozen --no-dev
uv run --no-sync python -m app.cli demo
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --no-access-log
```

Open **http://127.0.0.1:8000** and ask “When does the survey ferry depart Cedar Landing?” Expand the citation to check the departure against the original text. Switch to **Compare retrieval** to inspect the rankings for the same query.

![Live dashboard displaying a sourced ferry departure](docs/assets/reading-room.png)

## Architecture

```mermaid
flowchart LR
  UI[Reading room or API client] --> API[FastAPI]
  API --> U[Bounded upload and SHA-256]
  U --> DB[(SQLite source and jobs)]
  DB --> P[Resource-limited parser]
  P --> C[Chunks with source offsets]
  C --> E[Shared encoder]
  E --> I[(SQLite chunk and vector index)]
  API --> R[Collection-scoped search]
  I --> R
  R --> A[Quote selection and citation validation]
  A --> UI
```

Dense retrieval uses cosine similarity over normalized vectors. The demo uses deterministic hash vectors. The learned profile uses the pinned SentenceTransformers MiniLM model via ONNX Runtime. Sparse BM25 rewards matching terms adjusted for rarity and length. RRF combines their rank positions. An optional TinyBERT cross-encoder scores the top fused candidates jointly with the question.

```mermaid
flowchart LR
  Q[Question] --> D[Cosine top candidates]
  Q --> S[BM25 top candidates]
  D --> F[Reciprocal rank fusion]
  S --> F
  F --> X[Optional cross-encoder]
  F --> K[Top K evidence]
  X --> K
```

## Measured results

Held-out paraphrases and challenge questions on 11 synthetic documents. All three rows use actual MiniLM embeddings and the offline extractive answerer. Reranked also uses the learned cross-encoder.

|Mode|Recall@3|nDCG@3|Mean retrieval|Answer checks passed|
|---|---:|---:|---:|---:|
|Dense|1.000|0.959|28.3 ms|16/29|
|Hybrid|1.000|0.959|22.2 ms|15/29|
|Reranked|0.963|0.949|87.6 ms|15/29|

![Measured ranking quality and retrieval time](docs/assets/benchmark.png)

The short corpus favors retrieval. Only one of two unknown questions triggered abstention. Citation IDs and verbatim quote support passed on every returned claim. Answer correctness is an automatic gold-anchor proxy. See [methodology, operational metrics and fixture results](docs/EVALUATION_REPORT.md) and the [per-question outputs](evaluation/results/).

## API

```bash
curl -F 'file=@data/fieldnotes/ferry-operations.md' http://127.0.0.1:8000/upload
curl http://127.0.0.1:8000/documents
curl -H 'Content-Type: application/json' http://127.0.0.1:8000/ask \
  -d '{"question":"When does the survey ferry depart Cedar Landing?","mode":"hybrid","provider":"offline"}'
```

Poll /jobs/{job_id} until ready. The query parameter collection scopes document operations. /retrieve exposes ranked evidence without generation. /ask distinguishes answered, abstained and retrieval_only. /collections manages collection creation and listing. /config exposes nonsecret runtime settings. /docs and /openapi.json describe the API.

## Repository guide

|Path|Contents|
|---|---|
|app/|FastAPI, guard, parser, durable jobs, embeddings, ranking and constrained generation|
|app/static/|Buildless dashboard and original logo|
|data/fieldnotes/|Synthetic demonstration collection|
|evaluation/|Development and held-out labels, runner, raw results, chart|
|tests/|Offline regressions and provider failure tests|
|scripts/|Pinned model download and secret scanning|
|docs/|Audits, architecture decisions, benchmarks, release and learning materials|

Designed for one trusted local operator. Collection names separate results. Anyone able to reach the API can read, upload and delete. Original bytes remain in the local database. Remote providers are opt-in. Read [security boundaries](docs/SECURITY_REVIEW.md) and [known limitations](docs/KNOWN_LIMITATIONS.md).

**Run and evaluate** · [Demo, Docker and troubleshooting](docs/DEMO_GUIDE.md) · [Comparison screenshot](docs/assets/comparison.png) · [Evaluation](docs/EVALUATION_REPORT.md)

**Review the engineering** · [Initial audit](docs/INITIAL_AUDIT.md) · [Upgrade plan](docs/UPGRADE_PLAN.md) · [Final audit](docs/FINAL_AUDIT.md) · [Release decision](docs/RELEASE_READINESS.md) · [Case study](docs/PROJECT_CASE_STUDY.md)

**Study and contribute** · [Learning guide](docs/LEARNING_GUIDE.md) · [Interview preparation](docs/INTERVIEW_PREPARATION.md) · [Contributing](CONTRIBUTING.md) · [AI assistance](docs/AI_ASSISTANCE.md)

AI assistance was used for implementation, synthetic data, interface assets, tests and documentation. The original cloud design and estimates remain in docs/architecture.txt and docs/explanation.md as historical material.
