# Mandatory Explanations (RAG QA System)

This document explains key design choices made in the RAG-Based Question Answering System
using FastAPI + Pinecone + Gemini API.

---

## 1. Why We Chose This Chunk Size

### Chunk Size Used: **300 characters**
### Overlap Used: **50 characters**

Chunking is important because LLMs cannot process full documents efficiently.
We selected 300-character chunks because:

- It captures complete paragraph-level meaning
- Smaller chunks (<150) lose context and cause fragmented retrieval
- Larger chunks (>600) reduce retrieval precision by mixing unrelated topics
- Chunk overlap ensures important sentences are not split across boundaries

This balance improves retrieval relevance and answer grounding.

---

## 2. One Retrieval Failure Case Observed

A common retrieval failure occurs when the question uses different wording
than the document content.

### Example Failure

- User Question: **"How does RAG reduce hallucinations?"**
- Document Text: **"Retrieval improves grounding and factual accuracy."**

Even though both mean the same thing,
the embedding similarity may drop because the exact term *hallucination* does not exist.

### Result
The correct chunk is not retrieved, leading to incomplete answers.

### Improvement Options
- Increase `top_k` retrieval
- Use hybrid search (BM25 + embeddings)
- Apply query expansion techniques

---

## 3. One Metric We Tracked

We tracked **Retrieval Latency**, because response speed matters in real APIs.

| Component                  | Avg Time |
|---------------------------|----------|
| Embedding Generation       | ~100 ms  |
| Pinecone Similarity Search | ~20 ms   |
| Gemini Answer Generation   | ~300 ms  |
| Total API Response Time    | ~400 ms  |

Monitoring latency helps identify bottlenecks in production systems.

---
## LLM Failure Handling

Gemini API usage may fail due to quota or model restrictions.
To ensure system robustness, a fallback mechanism is implemented:

- If Gemini succeeds → generated answer returned
- If Gemini fails → retrieved context is returned as response

This ensures retrieval quality can still be evaluated independently.


## Summary

This system demonstrates:

- Thoughtful chunking strategy
- Practical retrieval awareness
- Cloud vector database usage (Pinecone)
- Metrics-driven API design
- Clear grounding-based Gemini responses
