# Security review

The original upload route gave caller-supplied names filesystem meaning. V2 stores the original bytes in a SQLite row under a generated identifier. Names are checked display metadata. Parameterized SQL scopes reads, jobs and deletions by collection. SHA-256 deduplicates within each collection.

Requests are counted while streaming, before multipart parsing. The default allows 4 MiB per file plus 16 KiB multipart overhead, eight simultaneous mutation/query requests, and 90 POST/DELETE requests per minute. Spool handles close on normal and rejected requests. UTF-8 validation, header checks, ZIP entry/expanded size limits and safe XML parsing precede publication. A separate parser process has a 512 MiB address-space limit, 10 seconds soft CPU time and a 15-second parent deadline. The worker commits vectors and completion together. A deleted pending job cannot publish orphan chunks.

Generation receives selected excerpts as untrusted data. Live providers can select exact excerpts. Output must have valid JSON and a source ID whose excerpt contains the proposed text. On failure the response carries retrieval_only and a null answer. Quote matching cannot establish relevance, truth, policy precedence or resistance to every embedded instruction. The offline selector can repeat instruction-like content as a quote. Nothing in a source can execute tools.

The dashboard uses same-origin API requests. The API rejects foreign browser origins and restricts Host names. Local processes remain trusted; there is no per-user authentication, encryption at rest, cumulative disk quota, audit trail of operators, or secure erasure guarantee. Mixed-text PDFs can contain pages without an extractable text layer. The Linux parser limits are resource controls, not a privilege sandbox. Supervise ingestion and keep parser dependencies updated.

Gemini sends the selected excerpts and question to Google only when explicitly selected and configured. The optional Pinecone comparison sends vectors and IDs to a configured index. Its temporary namespace is deleted on completion; crashes or failed cleanup can leave a remote copy. Verify cloud retention separately. Local defaults send neither documents nor queries to providers.

See FINAL_AUDIT.md for scans and tests. Tests exercise validation, origin, rate caps, index consistency, collection boundaries and structured output failure paths. This is a source review and defensive test suite.
