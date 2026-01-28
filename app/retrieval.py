from sentence_transformers import SentenceTransformer
from app.vectorstore import query_chunks

# ✅ Correct embedding model load
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def retrieve_chunks(question, top_k=3):
    query_vector = embedding_model.encode(question).tolist()

    matches = query_chunks(query_vector, top_k)

    return [m["metadata"]["text"] for m in matches]
