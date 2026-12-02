"""Operator-invoked Pinecone comparison. Upload vectors only to a temporary namespace."""

import argparse
import os
import re
from uuid import uuid4

import httpx
import numpy as np

from .ingestion import Service
from .settings import Settings


def compare(service: Service, collection: str, question: str, client: httpx.Client):
    rows = service.store.rows(collection)
    if not rows:
        return []
    namespace = "folio-eval-" + uuid4().hex
    by_id = {r["id"]: r for r in rows}

    def post(path, payload):
        result = client.post(path, json={"namespace": namespace, **payload})
        result.raise_for_status()
        return result.json()

    try:
        for i in range(0, len(rows), 64):
            post(
                "/vectors/upsert",
                {
                    "vectors": [
                        {"id": r["id"], "values": np.frombuffer(r["vector"], dtype="<f4").tolist()}
                        for r in rows[i : i + 64]
                    ]
                },
            )
        data = post(
            "/query",
            {
                "topK": 3,
                "vector": service.encoder.encode([question])[0].tolist(),
                "includeValues": False,
            },
        )
        return [(by_id[m["id"]]["name"], m["score"]) for m in data["matches"] if m["id"] in by_id]
    finally:
        try:
            post("/vectors/delete", {"deleteAll": True})
        except httpx.HTTPError as e:
            raise RuntimeError(f"Remote cleanup required for namespace {namespace}") from e


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collection")
    parser.add_argument("question")
    args = parser.parse_args()
    host = os.environ["PINECONE_INDEX_HOST"]
    if not re.fullmatch(r"[a-z0-9.-]+\.pinecone\.io", host):
        raise SystemExit("Invalid Pinecone index hostname")
    svc = Service(Settings())
    try:
        with httpx.Client(
            base_url="https://" + host,
            timeout=12,
            headers={
                "Api-Key": os.environ["PINECONE_API_KEY"],
                "X-Pinecone-Api-Version": "2025-10",
            },
        ) as client:
            print(compare(svc, args.collection, args.question, client))
    finally:
        svc.close()
