# Baseline audit

Audited commit `33eee4989c0d8c2014f2dec1f88b9d549b62f532`. File references below refer to that commit.

|Finding|Evidence|
|---|---|
|Caller controls destination and same-name overwrite|app/main.py lines 39–45 interpolates filename into an open-for-write path.|
|Upload and parsing are unbounded|main.py line 43 awaits a complete read. ingestion.py lines 17–23 read whole files and apply no size, page or content checks.|
|Repeated model initialization|Both ingestion.py line 7 and retrieval.py line 5 load MiniLM at import.|
|Fixed slicing loses structure|ingestion.py lines 10–20 slice after concatenating pages. Executing the original function in isolation returned lengths [260,10] for 260 identical characters, a redundant final fragment. Whitespace-only input yielded a chunk. Equal overlap and size raised ValueError.|
|Cloud configuration affects startup|vectorstore.py lines 7–17 require Pinecone key and index at import. llm.py line 7 constructs a Gemini client before serving.|
|Generation and provenance|llm.py line 13 hardcodes gemini-1.0-pro. Its catch-all returns context as an answer. ingestion.py lines 34–38 stores only text with random IDs. retrieval.py line 13 discards match metadata.|
|Blocking work|Async ask calls synchronous encoding, network search and generation directly at main.py lines 52–63.|
|Jobs and administration|BackgroundTasks has no persistent receipt. The three routes provide no status, deletion, listing or collection management.|
|Reproducibility|requirements.txt uses unpinned packages and names google-generativeai while llm.py imports google.genai. No tests, lock, CI, evaluation data or dashboard in the tracked tree.|
|Documentation|README quick start ends inside a code fence. docs/explanation.md gives approximate timings without a runner or observations. data/example_docs/sample.txt is a one-sentence example. docs/architecture.txt describes the cloud pipeline.|

The isolated vectorstore startup check raised “PINECONE_API_KEY missing in .env” with the key absent and client imports stubbed. The baseline scored 19/100. The original cloud path was source-reviewed. No live credentials or original end-to-end benchmark were used. Rubric breakdown appears in FINAL_AUDIT.md.
