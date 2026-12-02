# Folio independent engineering audit

This audit records the pre-publication review. See the [release checklist](RELEASE_READINESS.md) for the hosted verification.

**Decision: supervised local demonstration.** The reviewed candidate at `8d06a9e` earns **75/100**. The repaired review branch earns **81/100**. The earlier 82 is the implementation author's judgment. The largest deduction is answer reliability on questions whose wording or requested attribute differs from the source.

|Rubric|Maximum|Candidate|Reviewed release|Evidence and deduction|
|---|---:|---:|---:|---|
|Functionality|15|12|12|Four formats, persistent jobs and scoped queries work. Answer quality and remote generation limit usefulness.|
|Architecture and code quality|15|12|12|Source, job and vectors share a transaction domain. Full scans materialize the eligible collection on each search.|
|Technical depth and originality|15|12|12|Actual ONNX pooling, BM25, rank fusion and cross-encoding. Extractive generation relies on lexical overlap.|
|Testing and reliability|15|12|13|Restart, duplicate and deletion races covered. Added end-to-end format and storage admission regressions.|
|Evaluation and reproducibility|10|6|8|Original final reuses facts. Frozen new corpus and balanced latency check add independent evidence. Both corpora are small and synthetic.|
|Security and privacy|10|6|8|Local trust scope, parser limits and scoped SQL. Release adds aggregate budgets and limits local data exposure. Parser shares operator privileges.|
|Documentation|10|8|9|Real dashboard captures, reproducible commands, model provenance and explicit failed cases.|
|Deployment and CI/CD|5|3|3|Clean install and offline Docker execution verified. Hosted result pending.|
|User experience|5|4|4|Working upload, source expansion and ranking comparison. No accessibility study.|
|Total|100|75|81||

Original main at `33eee49` was source-reviewed. It has unpinned dependencies, import-time cloud configuration, background ingestion without persistent receipts, and no tracked tests, CI, benchmark or dashboard. The direction of improvement is credible. The historical 19/100 was not independently established by running its cloud application.

## Verification ledger

- Candidate: Python 3.12.15, 30 tests, 645/708 statements (91.10%). Release: 37 tests, 664/728 (91.21%). Ruff passed across app, evaluation, scripts and tests. Mypy passed on the configured app and evaluation modules. Model inference also ran separately from pytest.
- Fresh locked runtime installation seeded all 11 documents. The built non-root image indexed the demo and returned a cited 06:40 answer over internal loopback with container networking disabled. Installation and the first learned-model download require connectivity or cached artifacts.
- Actual multipart PDF, DOCX, UTF-8 TXT and Markdown uploads reached ready and remained searchable after restart. Interrupted running jobs requeue. Concurrent duplicate submissions converge. A deletion during encoding cannot publish orphan chunks. Job lookups, retrieval and deletes use collection scope.
- Headless Brave exercised a real answer, citation expansion, three-mode comparison and mobile width. README screenshots are captures of this service. Actionlint passed. GitHub reported zero runs for the candidate. Hosted review-head CI awaits publication.
- Both ONNX files and tokenizers matched the upstream file identifiers at the model revisions in scripts/models.py. The four-case live local Qwen2.5 0.5B candidate run returned retrieval_only four times. The historical run returned two validated answers. Neither run established reliable generation. Gemini and Pinecone were exercised through test doubles only. See evaluation/results/audit/ollama-candidate.json.

## Security disposition

|Finding|Assessment and repair|
|---|---|
|External scripts on privileged API documentation pages|High potential impact for local documents. The candidate loaded executable assets from a CDN. Swagger and ReDoc now use pinned local assets and a same-origin content policy.|
|Environment proxies on local generation|High confidentiality impact when a proxy applies to loopback. Ollama now bypasses proxy discovery. Regression checks distinguish local and cloud transports.|
|Cumulative source and index growth|Availability risk even with per-file limits. Transactional admission caps document count, retained source bytes, chunks and excerpt bytes across collections. Concurrent ordinary uploads exercise the boundary. Failed publication leaves zero partial chunks.|
|Parser subprocess environment and diagnostics|Unnecessary credential and diagnostic exposure. Parser launch now supplies a minimal environment, discards stderr and accepts controlled error messages.|
|Document inputs and cleanup|Display filenames never select a destination. PDF page and text caps, ZIP entry and expanded-size checks, safe XML parsing, parser CPU/address-space limits and parent timeout bound individual jobs. Request spools are context-managed. This is source review and ordinary boundary testing, without hostile-file stress testing.|
|Access and injection|Anyone with API access has operator privileges. Collection filters organize data. Exact-quote validation and text-only DOM rendering limit output behavior. A source can still induce an irrelevant or misleading quotation.|
|Residual storage and providers|Logical admission limits exclude WAL, free pages, metadata and backups. SQLite deletion gives no secure-erasure guarantee. Gemini transmits selected text when enabled. Pinecone cleanup after process failure requires operator intervention.|

The installed-environment advisory scan reported no known vulnerabilities. Tracked source review covered the upload fixtures, synthetic documents, benchmark outputs, screenshots, lockfile origins and environment example. Runtime databases, credentials, model weights and private documents are outside the proposed Git changes. Automated scans cannot establish ownership or detect every secret.

## Retrieval, transfer and timing

The field-manual reruns reproduced every non-timing per-case output in the original semantic and offline final reports. Independent reconstruction from filename, section, anchor and rank matched recall, precision, MRR and nDCG. The means exclude two unknowns for ranking and include them for answer checks. All 25 distinct final gold triples occur in development. Twenty-five of the 27 answerable questions reuse a complete development gold set. Two recombine existing targets.

|Learned mode|Field recall / nDCG @3|Field passes|Original / audit single-pass mean ms|Workshop recall / nDCG @3|Workshop passes|
|---|---|---:|---:|---|---:|
|Dense|1.000 / 0.959|16/29|28.3 / 10.3|1.000 / 1.000|6/13|
|Hybrid|1.000 / 0.959|15/29|22.2 / 17.7|1.000 / 0.959|6/13|
|Reranked|0.963 / 0.949|15/29|87.6 / 47.5|1.000 / 0.959|6/13|

Field labels can credit an anchor such as “river probe” even when the requested value is its calibration reference. The original nDCG counts newly covered targets once per rank. Each labelled target occupies a distinct relevant passage here. Applying that formula to overlapping or multi-target chunks would require revisiting the ideal ranking.

Workshop documents, questions, exact required sentences and the scoring rule were frozen at `d0f81f4` before the dev experiment. Nine questions are answerable and four are unknown. Two cards serve as distractors. Learned dense returned 10 relevant excerpts among 27 for the answerable cases. All 14 emitted quotes bound to source text, but the current kiln duration also received a retired duration, and the viscosity question received an oil-change interval. Five of nine answerable questions passed. Only the off-topic unknown triggered abstention. Across all three offline hash modes recall and nDCG were 0.889, with the same 6/13 strict passes.

Original timings run the modes in a fixed sequence and include first-use costs. On an Intel i7-5600U, a separate warmed run rotated mode order over three repetitions of 29 questions. Mean / median / p95 retrieval milliseconds were 34.6 / 26.5 / 81.7 dense, 37.2 / 29.4 / 84.6 hybrid and 73.8 / 66.4 / 137.8 reranked. These are single-client in-process measurements. Dense is a reasonable learned default on both corpora. Hybrid remains worth comparing in the default hash profile.

## One repair cycle

The one selector experiment weighted query terms by inverse frequency across candidate sentences. Unseen terms retained weight in the denominator. The overlap floor, 0.45 threshold and maximum of three tied quotes remained in place. On development it raised unknown abstentions from 1/2 to 2/2 on both dense profiles. Total passes stayed 25/29 for hash dense and fell from 25/29 to 24/29 for learned dense. The preregistered acceptance rule failed. The release retains the original selector and ranking. No workshop case was used to tune the application.

[Run the benchmarks](../README.md#measured-results) · [Frozen protocol](../evaluation/independent/PROTOCOL.md) · [Raw audit results](../evaluation/results/audit/) · [Release gates](RELEASE_READINESS.md) · [Résumé bullets](PROJECT_CASE_STUDY.md)
