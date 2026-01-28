import os
from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

api_key = os.getenv("PINECONE_API_KEY")
index_name = os.getenv("PINECONE_INDEX_NAME")

if not api_key:
    raise ValueError("PINECONE_API_KEY missing in .env")

if not index_name:
    raise ValueError("PINECONE_INDEX_NAME missing in .env")

pc = Pinecone(api_key=api_key)
index = pc.Index(index_name)


def upsert_chunks(vectors):
    index.upsert(vectors=vectors)


def query_chunks(query_embedding, top_k=3):
    return index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True
    )["matches"]
