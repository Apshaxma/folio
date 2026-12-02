# Final engineering audit

This audit records the pre-publication review. See the [release checklist](RELEASE_READINESS.md) for the hosted verification.

Local review of upgrade/v2 against baseline 33eee498. Scores are engineering judgments on the specified rubric. Benchmark numbers come from the recorded runs.

|Category|Maximum|Before|After|Evidence and deduction|
|---|---:|---:|---:|---|
|Core functionality|15|5|13|Four formats, persistent jobs, scoped query and deletion, three answer states. Live generation remains inconsistent.|
|Architecture and code quality|15|4|12|Single transaction domain, scoped settings, parser process and reusable encoder. Exact-scan retrieval materializes the eligible collection.|
|Technical depth and originality|15|4|12|Implemented BM25 and RRF, CPU MiniLM pooling, real cross-encoder and controlled ablations. Small, related-topic corpus.|
|Testing and reliability|15|1|13|Offline API, recovery, deletion-during-indexing, concurrent duplicate uploads and provider failures. Cloud integration coverage relies on test doubles.|
|Evaluation and reproducibility|10|0|8|58 questions, separate splits, model revisions, per-query runs, clean lock install. Shared facts and automated labels limit external validity.|
|Security and privacy|10|1|7|Bounded parser, generated IDs, source validation, origin checks and secret/dependency scans. One trusted operator, no aggregate quota.|
|Documentation|10|3|9|Audits, commands, actual screenshots and benchmark, exercises, case study, interview script. No independent usability trial.|
|Deployment and CI/CD|5|0|4|Built and queried the non-root Docker image; workflow is committed. Hosted CI has not run on this local branch.|
|User experience|5|1|4|Browser-tested dashboard, citations, pipeline comparison and narrow viewport. No assistive-technology study or multi-turn query resolution.|
|**Total**|**100**|**19**|**82**|Local portfolio demonstration candidate.|

## Verification ledger

|Check|Local outcome|
|---|---|
|Python 3.12, pytest with coverage of all app modules|30 passed, 91% statement coverage (645/708 statements). Includes tests of actual HTTP entry points, atomic deletion and restart.|
|Ruff and mypy|Ruff passed across app, evaluation, scripts and tests. Mypy passed for 18 source files, including application and evaluation code.|
|Clean runtime install|Separate empty environment, uv sync --locked --no-dev, then the credential-free demo indexed all 11 documents.|
|Dependency scan|pip-audit --local on the installed development + semantic environment reported no known vulnerabilities. This is a point-in-time advisory check.|
|Secret scan|detect-secrets on tracked text. Public model revision identifiers and a public Ollama model digest were reviewed. The final scan reported zero unreviewed candidates. The script matches those exact fields. Generated lockfile and PNGs are excluded.|
|Web|Headless Brave opened the running app, submitted the ferry question, expanded its source, ran the three-mode comparison and checked horizontal overflow at 390px. The two screenshots are committed.|
|Container|Built the hash-locked runtime on a digest-pinned Python base, indexed the sample inside the container, queried health and obtained the cited 06:40 ferry departure over loopback.|
|Retrieval and generation|Actual MiniLM/TinyBERT CPU runs, separate hash-vector controls, extractive answer scoring, and a four-case live Ollama check. Full results in EVALUATION_REPORT.md.|
|Remote systems|Gemini and Pinecone live connectivity and GitHub Actions execution remain unverified.|

No open-source license was assigned. The original commit and main branch remain available. See [initial audit](INITIAL_AUDIT.md), [release decision](RELEASE_READINESS.md) and [data boundaries](SECURITY_REVIEW.md).
