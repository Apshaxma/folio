# RAG QA System (Gemini + Pinecone)

This project is a Retrieval-Augmented Generation (RAG) based Question Answering system.

## Features
- Upload PDF/TXT documents
- Chunk + Embed with SentenceTransformers
- Store vectors in Pinecone
- Retrieve top chunks with similarity search
- Answer generation using Google Gemini API
- Background ingestion
- Rate limiting

---
## Gemini API Note

Gemini free-tier quota may be limited in some accounts.
If Gemini is unavailable, the system automatically falls back
to returning retrieved Pinecone context instead of crashing.

This ensures the RAG pipeline remains functional.


## Setup

### Install dependencies
```bash
pip install -r requirements.txt
