# Learn the system by following one question

Start with “When does the survey ferry depart Cedar Landing?” Run the demo and inspect the JSON from /retrieve before looking at /ask. Find the source text, its section, and the exact characters used to support 06:40.

## From text to vectors

A retrieval system ranks units of evidence. The unit here is usually a section-bounded chunk. In app/chunking.py, each chunk stores offsets into the extracted page string. A fixed 300-character window is cheap but can split “06:40”. The tokens strategy counts whitespace-delimited spans. Sentence strategy moves a window boundary back to punctuation or a paragraph break. Metadata strategy also prevents crossing Markdown headings. Overlap repeats some words so a boundary does not erase context. More overlap costs more vectors and can return nearly identical passages.

The learned encoder uses its own subword tokenizer. Its vocabulary maps text to integer IDs; attention masks distinguish real tokens from padding. A Transformer uses attention weights proportional to softmax(QKᵀ/√d) to build context-dependent token representations. In app/embedding.py, MiniLM produces token vectors; mask-weighted mean pooling produces one vector per passage, then normalize scales it to length one. The offline encoder hashes words into 384 signed buckets, so vocabulary overlap and collisions drive its scores. Neither its scores nor lexical reranking measure neural performance.

Cosine similarity is x·y/(‖x‖‖y‖). For unit vectors the denominator is one. Euclidean distance measures straight-line separation. Squared Euclidean distance between unit vectors is 2−2(x·y), giving the same ordering in reverse. Try vectors (1,0), (0,1) and (0.8,0.6) by hand. Then check the exact search expression in app/retrieval.py:

```python
dense = np.stack([np.frombuffer(r["vector"], dtype="<f4") for r in rows]) @ vec
```

SQLite stores float32 vector bytes alongside provenance. Exact search reads every eligible vector. Cost grows approximately as chunk count times dimension. FAISS supplies similarity-search indexes such as flat search and approximate inverted indexes. A vector database also manages storage, filters and remote access. Replacing exact search with an approximate index introduces another source of lost recall. Measure this separately from chunking.

## From rankings to evidence

TF-IDF weights a term by local term frequency and inverse document frequency. Rare identifiers can carry more information than common words. BM25 adds frequency saturation and a passage-length correction. In bm25(), each query term contributes IDF × tf × 2.2 / (tf + 1.2 × (0.25 + 0.75 × length/average_length)). Inspect the difference between DELTA-7 and DELTA-9 in the station documents.

Fusion combines ranks because BM25 and cosine scores use different scales. In fuse(), a result at rank r contributes 1/(60+r) per list. A candidate ranked second in two lists receives 2/62, which beats the 1/61 of a single first-place result. A cross-encoder evaluates query and candidate jointly, allowing word-level interaction. It must repeat the forward pass for each candidate pair. If the relevant chunk is outside its input depth it cannot recover it.

## From evidence to an answer

Retrieval-augmented generation supplies retrieved context at answer time. Inspect app/llm.py. The system prompt defines a constrained quotation task. The user payload encodes a question and separate evidence records. A budget clips excerpts before the request. A returned claim must cite an ID included in this context and be a substring of the cited excerpt. A valid exact quotation can answer a different question or quote a retired policy. The facts field holds quotations. Inferences stays empty in this release. Offline answers use lexical coverage to select a sentence and can over-answer when only the topic matches.

## How to measure the gap

For binary relevance, recall@3 is relevant items found divided by all required items. Precision@3 divides the count of useful result positions by three. Reciprocal rank is 1 divided by the first useful rank. Discounted gain at rank r is 1/log₂(r+1); divide by the ideal gain to obtain nDCG. For one relevant passage at rank two, recall is 1, precision is 1/3, reciprocal rank is 0.5 and nDCG is about 0.631. Compare these with the answer flag on that same row in evaluation/results/final-semantic.json. Inspect a case that retrieved everything but abstained.

## How requests become durable

FastAPI validates the request schema, then runs synchronous route handlers in its worker pool. The ASGI guard counts the bytes arriving from the client. A SQLite transaction records the source and queued status. The worker claims a document, runs its parser in a child process, embeds in batches, then commits chunks and ready status together. A crash before publication leaves an interrupted job that startup requeues. A UNIQUE(collection,sha256) constraint resolves concurrent duplicate uploads. A file lock prevents two application workers from running recovery simultaneously.

The tests create temporary databases and inspect actual routes. The provider tests replace the network boundary with predictable HTTP behavior. Docker installs hash-pinned runtime dependencies and runs as an unprivileged user. CI rebuilds the environment, tests, scans, and builds the image on proposed changes. Publishing a release remains a separate operator decision.

## Independent exercises

1. Implement cosine and BM25 without NumPy. Check a three-passage example against retrieve() and explain ties.
2. Add a long invented manual to a development-only corpus. Compare 40 and 120 word windows at equal overlap. Report recall, top-three text length and database bytes.
3. Change a mock model response to cite a different passage with the same sentence. Explain which validations pass and why an evaluator may still reject the claim.
4. Write a test that deletes a document while encoding is paused. Make the pause deterministic with a threading event.
5. Implement a FAISS flat index on a separate branch and compare its nearest neighbors against SQLite exact search before trying any approximate index.

## Trace a failure on fresh documents

Open evaluation/independent/cases.json and find the loom viscosity question. Compare it with the matching row in evaluation/results/audit/workshop-semantic.json. The returned maintenance interval is a true quote. Identify the missing property. Then calculate the dense top-three excerpt precision across the nine answerable questions by dividing ten relevant hits by 27 returned excerpts. Explain how all ten targets can be present while 17 returned excerpts are distractors.
