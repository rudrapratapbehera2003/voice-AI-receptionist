from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    document: str
    page: int
    chunk_ref: str


class RetrievedChunk(BaseModel):
    text: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)
    citation: Citation


class HybridQuery(BaseModel):
    query: str
    filters: dict[str, Any] = Field(default_factory=dict)
    top_k: int = 6


class HybridResult(BaseModel):
    chunks: list[RetrievedChunk]
    citations: list[Citation]
