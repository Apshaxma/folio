# Case study · reliable evidence before fluent answers

The initial API accepted an upload, sent vectors to Pinecone and passed the best matches to Gemini. If Gemini failed, the response still populated the answer field. An operator could not inspect the job or tell which document supported a sentence.

V2 keeps the upload and question routes, introduces a durable source receipt, and binds every returned quotation to a document and a chunk. Original bytes and vectors share a database. That choice made restart and deletion behavior testable without a network account. The cost is a single-writer deployment and an exact scan that grows with the collection.

The most informative result came from separating retrieval and answer evaluation. For held-out semantic dense queries, recall@3 reached 1.000 while the automatic answer check passed 16 of 29 cases. The extractive generator sometimes abstained on a paraphrase even with the correct passage in hand. It also answered a related unknown. Replacing the retriever would miss both problems. Reranking was slower and lost a required passage on the final set. Retaining it as an inspection option makes that trade-off visible.

An independent audit froze eight workshop documents before making one development-only abstention experiment. Weighting rare question terms caught one additional development unknown, but lowered learned dense answer passes from 25 to 24 of 29. The review retained the original selector. On the workshop set the learned dense retriever found every required passage, while the selector passed 6/13 questions. The current-policy question returned simultaneous current and retired durations. The operator needs to inspect the document version as well as the quote.

## Résumé bullets

- Built a local FastAPI and SQLite document QA service with four ingestion formats, restartable jobs, collection-scoped deduplication and transactionally published citations and vectors.
- Evaluated MiniLM, BM25 rank fusion and TinyBERT on CPU. Measured dense Recall@3 of 1.000 on nine answerable questions from eight fresh synthetic documents and 6/13 strict answer passes including unknowns.
- Verified ingestion, restart and deletion with a 37-test suite covering 91% of application statements. Exercised the credential-free Docker demo over loopback with container networking disabled.

Choose bullets that reflect your own contribution and be prepared to explain the AI assistance disclosed in this repository.
