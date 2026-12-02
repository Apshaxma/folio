from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FOLIO_", env_file=".env", extra="ignore")
    data: Path = Path(".runtime")
    models: Path = Path(".models")
    embedding: Literal["offline", "minilm"] = "offline"
    reranker: Literal["lexical", "cross-encoder"] = "lexical"
    mode: Literal["dense", "hybrid", "reranked"] = "dense"
    strategy: Literal["fixed", "tokens", "sentence", "metadata"] = "metadata"
    size: int = Field(80, ge=8, le=2000)
    overlap: int = Field(10, ge=0)
    upload_bytes: int = Field(4194304, ge=512, le=16777216)
    max_documents: int = Field(256, ge=1)
    max_source_bytes: int = Field(64 << 20, ge=1)
    max_index_chunks: int = Field(4096, ge=1)
    max_index_bytes: int = Field(4_000_000, ge=1)
    max_chars: int = Field(250000, ge=100, le=2000000)
    max_pages: int = Field(150, ge=1, le=1000)
    candidates: int = Field(24, ge=10, le=100)
    depth: int = Field(12, ge=10, le=100)
    context_chars: int = Field(4200, ge=100, le=16000)
    rate: int = Field(90, ge=1)
    ollama_model: str = ""
    gemini_model: str = ""
    gemini_key: str = ""

    @model_validator(mode="after")
    def limits(self):
        if self.overlap >= self.size or self.depth > self.candidates:
            raise ValueError("Require overlap < size and depth <= candidates")
        return self
