# Case study · reliable evidence before fluent answers

The initial API accepted an upload, sent vectors to Pinecone and passed the best matches to Gemini. If Gemini failed, the response still populated the answer field. An operator could not inspect the job or tell which document supported a sentence.

V2 keeps the upload and question routes, introduces a durable source receipt, and binds every returned quotation to a document and a chunk. Original bytes and vectors share a database. That choice made restart and deletion behavior testable without a network account. The cost is a single-writer deployment and an exact scan that grows with the collection.

The most informative result came from separating retrieval and answer evaluation. For held-out semantic dense queries, recall@3 reached 1.000 while the automatic answer check passed 16 of 29 cases. The extractive generator sometimes abstained on a paraphrase even with the correct passage in hand. It also answered a related unknown. Replacing the retriever would miss both problems. Reranking was slower and lost a required passage on the final set. Retaining it as an inspection option makes that trade-off visible.

The next experiment needs fresh independently authored documents and unknowns, a blind human grading protocol, and a larger answer-generation budget. The current final questions should remain a regression suite.
