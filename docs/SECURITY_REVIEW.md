# Security review

The original upload route gave caller-supplied names filesystem meaning. V2 stores the original bytes in a SQLite row under a generated identifier. Names are checked display metadata. Parameterized SQL scopes reads, jobs and deletions by collection. SHA-256 deduplicates within each collection.

Requests are counted while streaming, before multipart parsing. The default allows 4 MiB per file plus 16 KiB multipart overhead, eight simultaneous mutation/query requests, and 90 POST/DELETE requests per minute. Spool handles close on normal and rejected requests. UTF-8 validation, header checks, ZIP entry/expanded size limits and safe XML parsing precede publication. A separate parser process has a 512 MiB address-space limit, 10 seconds soft CPU time and a 15-second parent deadline. The worker commits vectors and completion together. A deleted pending job cannot publish orphan chunks.

Generation receives selected excerpts as untrusted data. Live providers can select exact excerpts. Output must have valid JSON and a source ID whose excerpt contains the proposed text. On failure the response carries retrieval_only and a null answer. Quote matching cannot establish relevance, truth, policy precedence or resistance to every embedded instruction. The offline selector can repeat instruction-like content as a quote. Nothing in a source can execute tools.

The dashboard uses same-origin API requests. The API rejects foreign browser origins and restricts Host names. Local processes remain trusted; there is no per-user authentication, encryption at rest, physical filesystem quota, audit trail of operators, or secure erasure guarantee. Mixed-text PDFs can contain pages without an extractable text layer. The Linux parser limits are resource controls, not a privilege sandbox. Supervise ingestion and keep parser dependencies updated.

Gemini sends the selected excerpts and question to Google only when explicitly selected and configured. The optional Pinecone comparison sends vectors and IDs to a configured index. Its temporary namespace is deleted on completion; crashes or failed cleanup can leave a remote copy. Verify cloud retention separately. Local defaults send neither documents nor queries to providers.

See INDEPENDENT_AUDIT.md for the current scan scope and checks. Tests exercise validation, origin, rate caps, index consistency, collection boundaries and structured output failure paths. This is a source review and defensive test suite.

## Controls added in independent review

Source admission checks the total number of documents and stored source bytes across collections inside the write transaction, after checking for duplicates. Index publication checks chunk count and UTF-8 text bytes inside its write transaction. An over-budget job becomes failed with zero published chunks. Delete the failed receipt and re-upload after freeing space. Existing rows remain available after a settings change. SQLite pages, WAL, temporary files, metadata and backups can use additional space. Lowering a budget below existing usage requires operator cleanup to regain headroom.

Ollama connections bypass environment proxies. The parser gets a minimal environment and returns only controlled diagnostics. The same local OS user still owns the source database and the parser process. Interactive API documentation loads pinned assets locally. Its content policy restricts network requests to the application origin. The local dashboard and documentation were exercised with external browser requests blocked.
