# Run the reading room

From the repository root on Linux with uv installed:

```bash
uv sync --frozen --no-dev
uv run --no-sync python -m app.cli demo
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open http://127.0.0.1:8000. Ask “When does the survey ferry depart Cedar Landing?” Open a source and compare all three rankings. Create another collection, upload a small Markdown file, and watch the receipt reach ready. Delete the document and repeat retrieval. Use /docs for interactive API examples, including offline and /openapi.json for the machine-readable schema. The application dashboard assets ship locally.

### Learned retrieval

```bash
uv sync --frozen --extra semantic
uv run --no-sync python scripts/models.py
export FOLIO_EMBEDDING=minilm FOLIO_RERANKER=cross-encoder FOLIO_DATA=.runtime/semantic
uv run --no-sync python -m app.cli demo
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --no-access-log
```

Pinned ONNX weights load once per service, on first use. Model download needs network access once. Stop the server before using either CLI command. To change the model or chunk settings of an existing index, back up the stopped data directory and run `uv run --no-sync python -m app.cli rebuild` with the new settings. It clears derived chunks and requeues retained source bytes. Failed files can be deleted and uploaded again. A failed job exposes an error in the library and /jobs.

### Providers and container

Set FOLIO_OLLAMA_MODEL to an installed model served at 127.0.0.1:11434. Set FOLIO_GEMINI_MODEL to an available generateContent model ID and FOLIO_GEMINI_KEY to its API key. Restart to update the provider selector. Unsupported output, outages and citation errors produce retrieval-only results. Offline mode extracts sentences and requires no weights.

To compare Pinecone, stop Folio, configure PINECONE_API_KEY and PINECONE_INDEX_HOST for a 384-dimensional cosine index and run `uv run --no-sync python -m app.pinecone default "Which lamps does the night survey use?"`. The comparison uses a temporary namespace. Eventual consistency can produce incomplete matches immediately after upsert.

```bash
docker build -t folio:v2 .
docker volume create folio-data
docker run --rm -v folio-data:/srv/folio/.runtime folio:v2 python -m app.cli demo
docker run --rm -p 127.0.0.1:8000:8000 -v folio-data:/srv/folio/.runtime folio:v2
```

If startup reports a lock, stop the existing process using the same data directory. If source citations are missing on a scanned PDF, supply a document with a text layer. For collection validation, use lower-case letters, digits, hyphen and underscore, up to 48 characters. Changed source bytes create a new document; delete the superseded ID once the replacement reaches ready.

### Demonstrate a limitation

In the default field manuals, ask “What is the seed vault insurance premium?” Compare the returned quotation with the attribute requested. Then show the frozen workshop results in the independent audit, including all three topic-related unknowns. A successful citation click confirms the selected source and character range.

If an upload returns HTTP 507, check the four aggregate limits in .env.example. A failed index-capacity job retains source bytes. Delete that receipt, free capacity and upload again. Keep the data directory private and back it up with the service stopped.
