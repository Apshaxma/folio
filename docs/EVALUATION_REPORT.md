# Retrieval and answer evaluation

The tables below record the implementation run. The independent audit reproduced its quality rows, measured warm balanced-order latency, and added a fresh workshop corpus. [Independent results and commands](INDEPENDENT_AUDIT.md)

The 11 field manuals and 58 question variants were authored for this repository. Each of the two splits has 25 single-passage questions, two multi-source questions and two unknowns. Questions are disjoint; most final questions paraphrase development facts from the same documents. This is a held-out **question** test on a small synthetic collection. It gives little evidence about transfer to new corpora. The adversarial case places an instruction-like quotation in an incident record. It tests one narrow behavior.

Before the final runs, the chosen configuration was 80 whitespace units, 10 overlap, Markdown heading boundaries, cosine dense retrieval by default, 24 candidates, RRF constant 60, and reranking depth 12. Dense and hybrid tied on development section-aware nDCG. Reranking gained 0.014 for an additional 79 ms per search. Section boundaries preserve more precise provenance. On the other strategies each document fit inside a single chunk, making them easier targets. The experiment gives no evidence that sentence-aware chunking improves accuracy. Offline defaults use hashed embeddings to eliminate model downloads.

## Held-out results with real CPU models

MiniLM-L6-v2 with masked mean pooling; pipeline C adds the MS MARCO TinyBERT L2 cross-encoder. All three use the **offline extractive** answerer in this table.

|Mode|Recall@3|Precision@3|MRR@3|nDCG@3|Mean search ms|Answer pass|Evidence coverage|Mean retrieval + answer ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|dense|1.000|0.358|0.944|0.959|28.261|0.552|0.556|28.670|
|hybrid|1.000|0.358|0.944|0.959|22.205|0.517|0.556|22.474|
|reranked|0.963|0.346|0.944|0.949|87.602|0.517|0.556|88.090|

![Held-out rank quality and query latency](assets/benchmark.png)

## Held-out offline fixture

Hash vectors and a lexical overlap reranker. Both rerankers operate on the same fused candidate policy.

|Mode|Recall@3|Precision@3|MRR@3|nDCG@3|Mean search ms|Answer pass|Evidence coverage|Mean retrieval + answer ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|dense|0.907|0.321|0.852|0.862|4.428|0.483|0.537|5.170|
|hybrid|0.963|0.346|0.907|0.924|7.101|0.517|0.556|7.542|
|reranked|0.963|0.346|0.926|0.936|3.462|0.517|0.556|3.693|

## Development comparison

|Mode|Recall@3|Precision@3|MRR@3|nDCG@3|Mean search ms|Answer pass|Evidence coverage|Mean retrieval + answer ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|dense|1.000|0.358|0.981|0.986|20.578|0.862|0.926|20.985|
|hybrid|1.000|0.358|0.981|0.986|25.666|0.862|0.926|26.036|
|reranked|1.000|0.358|1.000|1.000|99.937|0.862|0.926|100.239|

|Chunker|Chunks|SQLite bytes|Dense nDCG@3|Dense answer pass|Index seconds|
|---|---:|---:|---:|---:|---:|
|fixed|11|69632|1.000|0.897|11.88|
|tokens|11|69632|1.000|0.897|11.88|
|sentence|11|69632|1.000|0.897|12.47|
|metadata|25|98304|0.986|0.862|5.27|

## Interpretation and measurement

Ranking metrics are macro averages over 27 answerable questions per split. Gold relevance requires a matching filename and answer anchor, plus the expected section for metadata chunks. Duplicate hits for the same target receive no additional credit. Precision divides by K even when fewer results exist. MRR and nDCG use the first K ranks. Generation's all-or-nothing proxy requires each gold anchor to appear in a claim citing a relevant chunk, with no claim citing only irrelevant chunks. Reported coverage is the fraction of gold anchors supported per answerable question. These are automatic proxies, not human assessments of semantic correctness.

On held-out semantic dense queries the answerer passed **16/29**. Both unknowns retrieved candidates; only one led to abstention. Returned quotes in all three modes had 100% valid citations, 100% substring support and 0% unsupported claims by the literal-match check. A correct ID and a verbatim quote do not establish that the question was answered. Inspect per-case answers and source ranks in [the semantic results](../evaluation/results/final-semantic.json).

The selected configuration indexed 11 documents into 25 chunks in 4.86 s (2.27 docs/s). The main SQLite file occupied 98,304 bytes. Peak parent RSS for the complete run was 252.0 MiB. That includes native model allocations; it excludes peak child-parser RSS, model files and OS caches. Timings are single-pass means on this host, measured inside Python without HTTP/browser time. Modes ran sequentially; warm-up and other local activity influence latency. No significance or throughput-under-load claim follows from this sample.

## Reproduction

From the repo root, install the semantic extra and fetch the two pinned revisions as described in DEMO_GUIDE.md.

```bash
OPENBLAS_NUM_THREADS=1 uv run --no-sync python -m evaluation.run dev /tmp/folio-dev.json --semantic --strategy metadata
OPENBLAS_NUM_THREADS=1 uv run --no-sync python -m evaluation.run final /tmp/folio-final.json --semantic
uv run --no-sync python -m evaluation.run final /tmp/folio-fixture.json
uv run --script evaluation/chart.py
```

Use fixed, tokens, sentence and metadata for the chunking comparison. Fixed uses 300 characters and overlap 50. The other strategies use 80 whitespace units and overlap 10. All recorded outputs are in evaluation/results/. Model revisions are pinned in scripts/models.py. The local service uses one shared encoder and retains vectors between restarts. Query rewriting was left out because no controlled gain was established.

## Live Ollama generation check

A separate four-case development smoke test used local Qwen2.5 0.5B Q4_K_M with MiniLM retrieval. The first pass returned retrieval_only on all four cases. A bounded adapter change supplied Ollama a JSON schema and short, request-local citation IDs, which are validated and mapped back to the durable chunk IDs.

|Development question|Final outcome|Evidence observation|
|---|---|---|
|Ferry departure time|Retrieval only|The API returned evidence but no validated answer.|
|Incident label handling|Answered|The model quoted the quarantine decision and unrelated routing and repair passages.|
|Current vs retired retention|Answered|Both durations appeared, along with an unrelated reader-card passage.|
|Satellite launch date|Retrieval only|Generation did not produce a validated abstention.|

Two of four requests produced validated quotations. Both included irrelevant material. Under the all-required/no-extra criterion, zero of four passed. This was a development smoke check on four selected cases, with no held-out live-generation estimate. The complete requests' questions, results, model digest and timings are in [the final smoke results](../evaluation/results/ollama-smoke.json). The earlier attempt is retained for comparison. Reproduce with a local Ollama service, the recorded model and `uv run --no-sync python -m evaluation.provider_smoke`. Gemini and hosted Pinecone require separate live verification.
