from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi_offline import FastAPIOffline
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .ingestion import Service
from .llm import answer
from .rate_limit import Guard
from .retrieval import retrieve
from .schemas import (
    Answer,
    ApiError,
    Collection,
    CollectionInfo,
    Document,
    Health,
    QuestionRequest,
    Retrieval,
    RuntimeConfig,
)
from .settings import Settings
from .vectorstore import PUBLIC, Problem

STATIC = Path(__file__).parent / "static"


def create_app(cfg: Settings | None = None) -> FastAPI:
    cfg = cfg or Settings()

    @asynccontextmanager
    async def lifespan(app):
        service = Service(cfg)
        app.state.service = service
        service.thread.start()
        try:
            yield
        finally:
            service.close()

    api = FastAPIOffline(
        swagger_ui_parameters={"validatorUrl": None},
        title="Folio · Document Intelligence",
        version="2.0",
        lifespan=lifespan,
        responses={code: {"model": ApiError} for code in (403, 404, 409, 413, 415, 422, 429, 503, 507)},
    )
    api.add_middleware(Guard, cfg=cfg)
    api.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "testserver", "[::1]"],
    )

    def service() -> Service:
        return api.state.service

    @api.exception_handler(Problem)
    async def problem(req: Request, e: Problem):
        return JSONResponse({"error": e.message, "request_id": req.state.request_id}, e.code)

    @api.exception_handler(HTTPException)
    async def http_error(req: Request, e: HTTPException):
        return await problem(req, Problem(e.status_code, str(e.detail)))

    @api.exception_handler(RequestValidationError)
    async def validation(req: Request, e: RequestValidationError):
        return await problem(req, Problem(422, "Invalid request fields"))

    @api.get("/health", response_model=Health)
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.get("/config", response_model=RuntimeConfig)
    def config() -> dict:
        return dict(
            embedding_model=service().encoder.signature,
            reranker=cfg.reranker,
            default_mode=cfg.mode,
            upload_bytes=cfg.upload_bytes,
            providers=["offline"]
            + (["ollama"] if cfg.ollama_model else [])
            + (["gemini"] if cfg.gemini_key and cfg.gemini_model else []),
        )

    @api.get("/collections", response_model=list[CollectionInfo])
    def collections():
        return service().store.list_collections()

    @api.post("/collections", status_code=201, response_model=CollectionInfo)
    def create(info: CollectionInfo):
        with service().store.db() as db:
            if not db.execute(
                "INSERT OR IGNORE INTO collections VALUES (?)", (info.name,)
            ).rowcount:
                raise Problem(409, "Collection exists")
        return info

    @api.get("/documents", response_model=list[Document])
    def documents(collection: Collection = "default"):
        return service().store.documents(collection)

    @api.post("/upload", status_code=202, response_model=Document)
    def upload(file: UploadFile, response: Response, collection: Collection = "default"):
        raw = file.file.read(cfg.upload_bytes + 1)
        if len(raw) > cfg.upload_bytes:
            raise Problem(413, "Document too large")
        doc, created = service().store.register(collection, file.filename or "", raw)
        if not created:
            response.status_code = 200
        service().wake.set()
        return doc

    @api.get("/jobs/{job_id}", response_model=Document)
    def job(job_id: str, collection: Collection = "default"):
        with service().store.db() as db:
            row = db.execute(
                f"SELECT {PUBLIC} FROM docs WHERE collection=? AND id=?",
                (collection, job_id),
            ).fetchone()
            if not row:
                raise Problem(404, "Job not found")
            return dict(row)

    @api.delete("/documents/{uid}", status_code=204)
    def delete(uid: str, collection: Collection = "default"):
        with service().store.db() as db:
            if not db.execute(
                "DELETE FROM docs WHERE collection=? AND id=?", (collection, uid)
            ).rowcount:
                raise Problem(404, "Document not found")
        return Response(status_code=204)

    @api.post("/retrieve", response_model=Retrieval)
    def inspect(q: QuestionRequest):
        return retrieve(service(), q)

    @api.post("/ask", response_model=Answer)
    def ask(q: QuestionRequest):
        return answer(cfg, q, retrieve(service(), q))

    api.mount("/static", StaticFiles(directory=STATIC, check_dir=False), name="static")

    @api.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC / "index.html")

    return api


app = create_app()
