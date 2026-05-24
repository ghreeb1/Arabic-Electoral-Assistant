from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# Research Library — Semantic Search

class SearchRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Search query in Arabic or English",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Number of results to return",
    )
    alpha: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Weight for dense vs sparse retrieval (0.7 = 70% semantic)",
    )
    language_filter: Optional[str] = Field(
        default=None,
        description="Filter results by language code (e.g. 'ar', 'en')",
    )
    source_filter: Optional[str] = Field(
        default=None,
        description="Filter results by source file name",
    )


class RetrievedChunk(BaseModel):
    snippet: str = Field(..., description="Chunk text content")
    source_file: str = Field(..., description="Source PDF file name")
    page_number: int = Field(..., description="Exact page number in the source document")
    section: Optional[str] = Field(default=None, description="Section heading if detected")
    language: str = Field(..., description="Detected language of the chunk")
    score: float = Field(..., description="Hybrid retrieval score")
    chunk_id: str = Field(..., description="Unique chunk identifier")


class SearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[RetrievedChunk]

# RAG Chat — Grounded Knowledge Assistant

class ChatRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    role: ChatRole
    content: str


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=4000,
        description="User question in Arabic or English",
    )
    top_k: int = Field(
        default=7,
        ge=1,
        le=30,
        description="Number of context chunks to retrieve",
    )
    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=20,
        description="Conversation history for multi-turn context",
    )


class Citation(BaseModel):
    source_file: str = Field(..., description="Source PDF file name")
    page_number: int = Field(..., description="Exact page number")
    section: Optional[str] = Field(default=None, description="Section heading")
    snippet_preview: str = Field(
        ...,
        description="Brief excerpt from the cited chunk",
    )


class ChatResponse(BaseModel):
    answer: str = Field(..., description="Grounded answer from the assistant")
    citations: list[Citation] = Field(
        default_factory=list,
        description="Source citations for the answer",
    )
    grounded: bool = Field(
        default=True,
        description="Whether the answer is fully grounded in retrieved context",
    )
    context_used: int = Field(
        default=0,
        description="Number of context chunks used to generate the answer",
    )


# Text Restoration — AI-Powered OCR Correction

class TextRestorationRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=5,
        max_length=10000,
        description="Distorted or OCR-extracted text to restore (typically Arabic)",
    )


class TextRestorationResponse(BaseModel):
    original_text: str = Field(..., description="The input distorted text")
    restored_text: str = Field(..., description="The corrected and restored text")
    status: str = Field(..., description="Operation status (e.g., 'success')")
    model_used: str = Field(
        ...,
        description="The Groq model that was successfully used for restoration",
    )


# Health & Status

class CollectionStats(BaseModel):
    collection_name: str
    points_count: int
    status: str


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"
    collection: Optional[CollectionStats] = None
