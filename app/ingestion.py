import uuid
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader
from app.vectorstore import upsert_chunks

#  Correct embedding model load
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def chunk_text(text, chunk_size=300, overlap=50):
    chunks = []
    for i in range(0, len(text), chunk_size - overlap):
        chunks.append(text[i:i + chunk_size])
    return chunks


def extract_text(file_path):
    if file_path.endswith(".pdf"):
        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def ingest_document(file_path):
    text = extract_text(file_path)
    chunks = chunk_text(text)

    embeddings = embedding_model.encode(chunks)

    vectors = []
    for chunk, emb in zip(chunks, embeddings):
        vectors.append((
            str(uuid.uuid4()),
            emb.tolist(),
            {"text": chunk}
        ))

    upsert_chunks(vectors)

    return len(chunks)
