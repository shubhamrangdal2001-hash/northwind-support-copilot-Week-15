"""Typed data contracts for the Northwind Support Copilot (Pydantic v2).

Engineers reason in contracts, not vibes. Each component below declares its typed
input and output. The spike (`spike/derisk_spike.py`) mirrors the Chunk / RetrievedChunk
shapes with dataclasses so it stays dependency-light; these Pydantic models are the
production source of truth.

    pip install pydantic>=2
    python -c "import design.contracts as c; print(c.AnswerResponse.model_json_schema())"
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


# --------------------------------------------------------------------------- #
# Ingestion: Document -> Chunk -> EmbeddedChunk
# --------------------------------------------------------------------------- #
class SourceType(str, Enum):
    help = "help"
    changelog = "changelog"
    policy = "policy"


class Document(BaseModel):
    """A raw source document before chunking."""
    doc_id: str = Field(..., description="Stable id, e.g. the filename or CMS id")
    source_type: SourceType
    title: str
    text: str
    uri: str = Field(..., description="Where the doc lives (for citations)")
    updated_at: datetime
    region: Literal["US", "EU"] = "US"


class Chunk(BaseModel):
    """A retrievable unit of a document."""
    chunk_id: str
    doc_id: str
    source: str = Field(..., description="Source filename/title, surfaced in citations")
    ordinal: int = Field(..., ge=0, description="Position of the chunk within its document")
    text: str
    token_count: int = Field(..., ge=1)


class EmbeddedChunk(BaseModel):
    chunk: Chunk
    embedding: list[float]
    embedding_model: str = "text-embedding-3-small"

    @model_validator(mode="after")
    def _non_empty(self) -> "EmbeddedChunk":
        if not self.embedding:
            raise ValueError("embedding must not be empty")
        return self


# --------------------------------------------------------------------------- #
# Retrieval
# --------------------------------------------------------------------------- #
class RetrievalRequest(BaseModel):
    query: str = Field(..., min_length=1)
    k: int = Field(3, ge=1, le=20)
    source_filter: Optional[list[SourceType]] = None


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float = Field(..., description="Similarity score in [0,1]; higher is closer")


class RetrievalResult(BaseModel):
    request: RetrievalRequest
    chunks: list[RetrievedChunk]
    max_score: float = Field(..., description="Top score; used for the confidence gate")


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #
class Citation(BaseModel):
    source: str
    doc_id: str
    uri: str
    quote: Optional[str] = Field(None, description="Optional supporting snippet")


class AnswerRequest(BaseModel):
    query: str
    retrieval: RetrievalResult
    allow_action: bool = True


class BoundedAction(BaseModel):
    """The single bounded action the agent may take in v1."""
    kind: Literal["draft_reply", "order_lookup"]
    # draft_reply
    draft_text: Optional[str] = None
    # order_lookup
    order_id: Optional[str] = Field(None, pattern=r"^NW-\d{8}$")
    order_status: Optional[str] = None

    @model_validator(mode="after")
    def _shape(self) -> "BoundedAction":
        if self.kind == "order_lookup" and not self.order_id:
            raise ValueError("order_lookup requires an order_id like NW-12345678")
        if self.kind == "draft_reply" and not self.draft_text:
            raise ValueError("draft_reply requires draft_text")
        return self


class AnswerResponse(BaseModel):
    answer: str
    citations: list[Citation]
    grounded: bool = Field(..., description="True only if every claim maps to a citation")
    refused: bool = False
    refusal_reason: Optional[str] = None
    action: Optional[BoundedAction] = None
    # observability
    latency_ms: int = Field(..., ge=0)
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    retrieved_sources: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _grounded_needs_citations(self) -> "AnswerResponse":
        if self.grounded and not self.refused and not self.citations:
            raise ValueError("a grounded, non-refused answer must include >=1 citation")
        if self.refused and not self.refusal_reason:
            raise ValueError("a refusal must include a refusal_reason")
        return self


# --------------------------------------------------------------------------- #
# Evaluation (mirrors the spike)
# --------------------------------------------------------------------------- #
class EvalQuestion(BaseModel):
    id: str
    question: str
    gold: list[str] = Field(..., description="Filenames/doc_ids that truly hold the answer")


class EvalRow(BaseModel):
    id: str
    question: str
    gold: list[str]
    retrieved_sources: list[str]
    hit: bool
    top_source: str


class EvalReport(BaseModel):
    backend: str
    k: int
    n_docs: int
    n_chunks: int
    hit_rate: float = Field(..., ge=0.0, le=1.0)
    rows: list[EvalRow]


if __name__ == "__main__":
    # Tiny self-check that the contracts validate as intended.
    demo = AnswerResponse(
        answer="A reset link is valid for 30 minutes.",
        citations=[Citation(source="help_password_reset.md", doc_id="help_password_reset.md",
                            uri="corpus/help_password_reset.md")],
        grounded=True, latency_ms=1800, prompt_tokens=900, completion_tokens=40,
        retrieved_sources=["help_password_reset.md"],
    )
    print(demo.model_dump_json(indent=2))
