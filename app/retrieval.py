from collections import Counter
from math import log1p
from time import perf_counter

import numpy as np

from .embedding import tokens
from .ingestion import Service
from .schemas import Evidence, QuestionRequest, Retrieval


def bm25(query, docs):
    counts = [Counter(doc) for doc in docs]
    avg = sum(map(len, docs)) / max(1, len(docs)) or 1
    scores = np.zeros(len(docs))
    for word in set(query):
        df = sum(word in c for c in counts)
        idf = log1p((len(docs) - df + 0.5) / (df + 0.5))
        for i, c in enumerate(counts):
            tf = c[word]
            scores[i] += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * len(docs[i]) / avg))
    return scores


def fuse(*rankings):
    scores: dict[int, float] = {}
    for rank in rankings:
        for n, idx in enumerate(rank, 1):
            scores[idx] = scores.get(idx, 0.0) + 1 / (60 + n)
    return scores


def retrieve(s: Service, q: QuestionRequest) -> Retrieval:
    start = perf_counter()
    mode = q.mode or s.cfg.mode
    rows = s.store.rows(q.collection, q.document_id, q.section)
    hits = []
    if rows:
        vec = s.encoder.encode([q.question])[0]
        dense = np.stack([np.frombuffer(r["vector"], dtype="<f4") for r in rows]) @ vec
        order = sorted(range(len(rows)), key=lambda i: -dense[i])[: s.cfg.candidates]
        scores = dict(enumerate(dense.tolist()))
        if mode != "dense":
            terms = tokens(q.question)
            docs = [tokens(r["text"]) for r in rows]
            sparse = bm25(terms, docs)
            sparse_order = sorted(
                (i for i, v in enumerate(sparse) if v > 0), key=lambda i: -sparse[i]
            )
            scores = dict(fuse(order, sparse_order[: s.cfg.candidates]))
            order = sorted(scores, key=lambda i: -scores[i])
            if mode == "reranked":
                order = order[: s.cfg.depth]
                if s.cfg.reranker == "cross-encoder":
                    values = s.encoder.infer(
                        "tinybert", [(q.question, rows[i]["text"]) for i in order]
                    )
                else:
                    values = [
                        len(set(terms) & set(docs[i])) / max(1, len(set(terms))) for i in order
                    ]
                scores = dict(zip(order, values, strict=True))
                order = sorted(order, key=lambda i: -scores[i])
        hits = [Evidence(**rows[i], score=scores[i]) for i in order[: q.top_k]]
    return Retrieval(evidence=hits, mode=mode, retrieval_ms=(perf_counter() - start) * 1000)
