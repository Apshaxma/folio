# Interview preparation

**Why did you keep SQLite?** A single operator can persist source bytes, job state, vectors and offsets in one transaction domain. A separate vector service would require coordinating deletions and partial failures across two stores. Flat scans eventually become the bottleneck.

**How do you prevent model drift?** A persisted signature includes the model revision, chunk strategy, size and overlap. Startup refuses an incompatible index. A deliberate rebuild reprocesses the original bytes and atomically publishes each document.

**What proof do you have that hybrid search helps?** On the final semantic split, dense and hybrid achieved the same recall and nDCG at three. Under the hash fixture, fusion improved ranking. Show both tables and explain their different representations. Never claim a general hybrid advantage from this corpus.

**What does reranking cost?** It adds pairwise inference over up to 12 candidates. On the final semantic split it increased mean search time and lost some evidence in the top three. The dashboard permits inspection of changed rank positions.

**Why can an answer be wrong with perfect citation validity?** A citation can point to an exact quote about the wrong station. For an insurance-premium question, an answer about seed storage may reproduce a true sentence and still fail the task.

**How would you scale to multiple tenants?** Introduce identities and authorization on every document/job/query, per-tenant resource budgets, durable queue leases, scoped remote storage and an isolation test suite. Current collections trust the operator. At larger scale, benchmark sparse postings and approximate vector search against exact search before migration.

**What would you improve first?** The current extractive answerer misses paraphrases and sometimes answers unknown questions. Collect new independently authored questions, grade generated answers blind and tune abstention on development examples only. The final split is spent.

## Five-minute demonstration

|Time|Action and explanation|
|---|---|
|0:00–0:45|Open the populated reading room. Identify the embedding profile and distinguish the offline fixture from MiniLM.|
|0:45–1:30|Upload a new Markdown document with a heading. Show queued/ready status and re-upload it to demonstrate deduplication.|
|1:30–2:20|Ask a factual question, expand evidence, and verify the quotation and offsets against the source.|
|2:20–3:10|Compare dense, hybrid and reranked retrieval. Explain cosine, RRF and the cost of scoring pairs.|
|3:10–4:00|Ask a clearly unrelated question, then delete the uploaded document and repeat retrieval. Explain why a topic-related unknown can still fool the heuristic.|
|4:00–5:00|Show the held-out chart and a failed question. Explain why the release decision is limited to a supervised demonstration.|

**What changed your release recommendation?** On eight unseen workshop cards, learned dense retrieval placed all required sources in the top three for all nine answerable questions. The offline selector still gave the oil-change interval when asked for viscosity. Show the source and explain why the project is suitable for supervised document inspection.

**Which change did you reject?** Inverse sentence-frequency weighting caught the ferry price unknown on development. Learned dense answer passes dropped from 25/29 to 24/29. The preregistered rule protected answer coverage, so the release retains the original selector.
