from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Collection = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,47}$")]
Mode = Literal["dense", "hybrid", "reranked"]
Provider = Literal["offline", "ollama", "gemini"]


class CollectionInfo(BaseModel):
    name: Collection


class QuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)
    ]
    collection: Collection = "default"
    mode: Mode | None = None
    provider: Provider = "offline"
    top_k: int = Field(3, ge=1, le=10)
    document_id: str | None = Field(None, max_length=64)
    section: str | None = Field(None, max_length=256)


class Document(BaseModel):
    id: str
    name: str
    status: Literal["queued", "running", "ready", "failed"]
    job_id: str
    chunks: int
    error: str | None
    collection: str
    sha256: str


class Evidence(BaseModel):
    id: str
    document_id: str
    name: str
    page: int | None
    section: str | None
    start: int
    end: int
    text: str
    score: float


class Retrieval(BaseModel):
    evidence: list[Evidence]
    retrieval_ms: float
    mode: Mode


class Claim(BaseModel):
    text: str
    citations: list[str]


class Answer(Retrieval):
    question: str
    answer: str | None
    retrieved_chunks: list[str]
    facts: list[Claim]
    inferences: list[Claim]
    generation_ms: float
    detail: str | None
    status: Literal["answered", "abstained", "retrieval_only"]


class Health(BaseModel):
    status: Literal["ok"]


class RuntimeConfig(BaseModel):
    embedding_model: str
    reranker: Literal["lexical", "cross-encoder"]
    default_mode: Mode
    upload_bytes: int
    providers: list[Provider]


class ApiError(BaseModel):
    error: str
    request_id: str
