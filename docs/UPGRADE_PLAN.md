# Bounded upgrade cycle

1. Preserve the base commit on a separate branch. Trace an upload and a query, identify trust boundaries, and record reproducible baseline defects.
2. Deliver one local service with a durable queue and transactional source/index lifecycle. Accept when duplicate requests converge and interrupted jobs restart.
3. Implement independent dense, fusion and reranked searches with shared embeddings. Accept when all modes return source locations on the same corpus.
4. Wire evidence and provider status through the public HTTP interface and dashboard. Accept when an operator can upload, query, inspect and delete a real document.
5. Freeze the synthetic splits, compare chunk strategies and ranking on dev, then run the selected strategy on final once. Retain per-query outputs.
6. Run offline tests, static checks, scans and clean installation. Record verification limits, screenshots and a reviewable commit. Stop after this cycle.
