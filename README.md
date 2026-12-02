![Folio · Document Intelligence](docs/assets/banner.svg)

# Folio

[![Verify · review branch](https://github.com/Apshaxma/rag-qa-system/actions/workflows/check.yml/badge.svg?branch=codex%2Findependent-audit&event=push)](https://github.com/Apshaxma/rag-qa-system/actions/workflows/check.yml?query=branch%3Acodex%2Findependent-audit)

Folio is a supervised, single-operator prototype for asking questions about local documents. Each answer opens onto the passage it quotes. Upload PDF, DOCX, Markdown or UTF-8 text. The default demo runs without API keys or model downloads.

**Local verification** · Python 3.12 · SQLite · 37 tests passed · 91% statement coverage. The independent review recommends a supervised local demo. [Independent audit](docs/INDEPENDENT_AUDIT.md) · [Release decision](docs/RELEASE_READINESS.md)

## Try the reading room

From this checkout on Linux with uv installed:

```bash
uv sync --frozen --no-dev
uv run --no-sync python -m app.cli demo
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --no-access-log
```

Open **http://127.0.0.1:8000** and ask “When does the survey ferry depart Cedar Landing?” Expand the citation to check the departure against the original text. Switch to **Compare retrieval** to inspect the rankings for the same query.

![Live dashboard displaying a sourced ferry departure](docs/assets/reading-room.png)

### Run with Docker

```bash
docker build -t folio:v2 .
docker volume create folio-data
docker run --rm -v folio-data:/srv/folio/.runtime folio:v2 python -m app.cli demo
docker run --rm -p 127.0.0.1:8000:8000 -v folio-data:/srv/folio/.runtime folio:v2
```

Stop the server before seeding or rebuilding the same volume. The image starts with the credential-free profile.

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
  D --> K[Top K evidence in dense mode]
  D --> F[Reciprocal rank fusion]
  S --> F
  F --> X[Optional cross-encoder]
  F --> H[Top K hybrid evidence]
  X --> T[Top K reranked evidence]
```

BM25 scores a term using its frequency in a passage, its rarity in the collection and the passage length. In hybrid mode, each retrieved passage earns `1 / (60 + rank)` from each list containing it. Summing these contributions lets a passage that ranks well in both lists rise without calibrating cosine and BM25 scores. Learned reranking jointly scores each question–passage pair among the top 12 fused candidates before selecting the final passages.

![Dashboard comparing the three rankings](docs/assets/comparison.png)

|Profile|What actually runs|
|---|---|
|Default demo|Deterministic signed hash embeddings, optional lexical reranking, and an extractive sentence selector. All run locally.|
|Learned retrieval|Pinned MiniLM embeddings and optional TinyBERT cross-encoding on CPU. Download the weights once. The benchmark answerer still selects sentences.|
|Optional local generator|Ollama processes selected excerpts on loopback. The independent four-question smoke run returned retrieval-only four times.|
|Optional hosted services|Gemini receives selected excerpts when configured and selected. The separate Pinecone comparison sends vectors and IDs. Both adapters have test-double coverage only.|

## Measured results

MiniLM and TinyBERT ran locally on CPU. All answer checks below used the offline sentence selector. The first corpus contains 11 field manuals and 29 questions. All 25 distinct gold facts also appear in development. The workshop corpus contains eight new documents and 13 questions frozen before the repair decision.

|Corpus|Mode|Recall@3|nDCG@3|Answer passes|Unknowns abstained|
|---|---|---:|---:|---:|---:|
|Field manuals|Dense|1.000|0.959|16/29|1/2|
|Field manuals|BM25 + dense, RRF|1.000|0.959|15/29|1/2|
|Field manuals|RRF + TinyBERT|0.963|0.949|15/29|1/2|
|Workshop|Dense|1.000|1.000|6/13|1/4|
|Workshop|BM25 + dense, RRF|1.000|0.959|6/13|1/4|
|Workshop|RRF + TinyBERT|1.000|0.959|6/13|1/4|

On the workshop question about oil viscosity, Folio quoted the correct document's **oil-change interval**. All 14 dense answer quotes were traceable. Five of nine answerable questions passed strict grading and only the off-topic unknown triggered abstention. Workshop grading requires every labelled source sentence and rejects extra claims. Field-manual grading uses answer anchors, so the two pass rates measure different tasks.

In a separate timing run with warm models and balanced mode order, mean field-manual retrieval took **34.6 ms dense, 37.2 ms hybrid and 73.8 ms reranked** across 87 queries per mode. Timings exclude HTTP and answering. Dense remains the simplest learned default supported by these corpora. In the credential-free hash profile, hybrid improved field-manual recall from 0.907 to 0.963.

![Warm mean retrieval latency for dense, hybrid and reranked search](docs/assets/warm-latency.svg)

Reproduce from the repo root after installing the semantic extra and downloading the pinned models.

```bash
uv sync --frozen --extra semantic
uv run --no-sync python scripts/models.py
OPENBLAS_NUM_THREADS=1 uv run --no-sync python -m evaluation.run final /tmp/folio-field.json --semantic
OPENBLAS_NUM_THREADS=1 uv run --no-sync python -m evaluation.independent_eval /tmp/folio-workshop.json --semantic
OPENBLAS_NUM_THREADS=1 uv run --no-sync python -m evaluation.time_fieldnotes
```

Omit `--semantic` from either quality run to reproduce the hash-vector and lexical controls. [Audit and failure analysis](docs/INDEPENDENT_AUDIT.md) · [Full evaluation methodology](docs/EVALUATION_REPORT.md) · [Per-question results](evaluation/results/audit/)

## API

```bash
curl -F 'file=@data/fieldnotes/ferry-operations.md' http://127.0.0.1:8000/upload
curl http://127.0.0.1:8000/documents
curl -H 'Content-Type: application/json' http://127.0.0.1:8000/ask \
  -d '{"question":"When does the survey ferry depart Cedar Landing?","mode":"hybrid","provider":"offline"}'
```

A new upload returns HTTP 202. An identical file in the same collection returns the existing receipt with HTTP 200. Storage admission can return HTTP 507. Poll /jobs/{job_id} until ready. Use the collection query parameter for upload, listing, job lookup and DELETE /documents/{id}. Supply collection in the JSON body for queries. /retrieve exposes ranked evidence without generation. /ask distinguishes answered, abstained and retrieval_only. /collections manages collection creation and listing. /config exposes nonsecret runtime settings. /docs and /openapi.json describe the API.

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

Designed for one trusted local operator. Collection names separate results. Anyone able to reach the API can read, upload and delete. Original bytes remain in the local database. Remote providers are opt-in. By default Folio admits up to 256 documents and 64 MiB of source bytes across collections, plus 4,096 indexed chunks and 4,000,000 UTF-8 excerpt bytes. Read [security boundaries](docs/SECURITY_REVIEW.md) and [known limitations](docs/KNOWN_LIMITATIONS.md).

[Five-minute walkthrough](docs/INTERVIEW_PREPARATION.md#five-minute-demonstration) · [Verified résumé bullets](docs/PROJECT_CASE_STUDY.md#résumé-bullets)

**Run and evaluate** · [Demo, Docker and troubleshooting](docs/DEMO_GUIDE.md) · [Comparison screenshot](docs/assets/comparison.png) · [Evaluation](docs/EVALUATION_REPORT.md)

**Review the engineering** · [Initial audit](docs/INITIAL_AUDIT.md) · [Upgrade plan](docs/UPGRADE_PLAN.md) · [Implementation audit](docs/FINAL_AUDIT.md) · [Independent audit](docs/INDEPENDENT_AUDIT.md) · [Release decision](docs/RELEASE_READINESS.md) · [Case study](docs/PROJECT_CASE_STUDY.md)

**Study and contribute** · [Learning guide](docs/LEARNING_GUIDE.md) · [Interview preparation](docs/INTERVIEW_PREPARATION.md) · [Contributing](CONTRIBUTING.md) · [AI assistance](docs/AI_ASSISTANCE.md)

AI assistance was used for implementation, synthetic data, interface assets, tests and documentation. The original cloud design and estimates remain in docs/architecture.txt and docs/explanation.md as historical material.
