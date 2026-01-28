from fastapi import FastAPI, UploadFile, BackgroundTasks, Request
from fastapi.responses import PlainTextResponse
import os

from slowapi.errors import RateLimitExceeded
from app.rate_limit import limiter

from app.ingestion import ingest_document
from app.schemas import QuestionRequest
from app.retrieval import retrieve_chunks
from app.llm import generate_answer

app = FastAPI(
    title="RAG-Based Document QA System",
    description="""
Upload documents (PDF/TXT) and ask questions using:
- Pinecone vector retrieval
- Gemini LLM answering
- Background ingestion pipeline
""",
    version="1.0.0"
)

UPLOAD_FOLDER = "data/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    lambda r, e: PlainTextResponse("Rate limit exceeded", status_code=429)
)

@app.post(
    "/upload",
    tags=["Document Ingestion"],
    summary="Upload a document for embedding + storage",
    description="Accepts PDF or TXT file. Processes it in background and stores embeddings into Pinecone."
)
async def upload(file: UploadFile, background_tasks: BackgroundTasks):
    path = f"{UPLOAD_FOLDER}/{file.filename}"

    with open(path, "wb") as f:
        f.write(await file.read())

    background_tasks.add_task(ingest_document, path)

    return {"status": "success", "message": "Document ingestion started"}

@app.post("/ask")
@limiter.limit("5/minute")
async def ask(request: Request, req: QuestionRequest):
    chunks = retrieve_chunks(req.question)

    if not chunks:
        return {
            "question": req.question,
            "answer": "No relevant document chunks found.",
            "retrieved_chunks": []
        }

    context = "\n".join(chunks)

    answer = generate_answer(context, req.question)

    return {
        "question": req.question,
        "retrieved_chunks": chunks,
        "answer": answer
    }


@app.get("/")
def home():
    return {"status": "RAG API running successfully"}
