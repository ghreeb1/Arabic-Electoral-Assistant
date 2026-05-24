from __future__ import annotations
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from config import get_settings, Settings
from schemas import (
    SearchRequest,
    SearchResponse,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    CollectionStats,
    TextRestorationRequest,
    TextRestorationResponse,
)
from services.qdrant_service import QdrantService
from services.gemini_service import GeminiService
from services.text_restoration_service import TextRestorationService

# Logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Service singletons (initialized in lifespan)

qdrant_service: QdrantService | None = None
gemini_service: GeminiService | None = None
text_restoration_service: TextRestorationService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):

    global qdrant_service, gemini_service, text_restoration_service

    settings = get_settings()

    # --- Qdrant ---
    qdrant_service = QdrantService(settings)
    qdrant_service.connect()
    info = qdrant_service.get_collection_info()
    logger.info(
        "Qdrant ready — collection '%s' with %d points",
        info["collection_name"],
        info["points_count"],
    )
    
    logger.info("Pre-loading embedding model (this may take a few minutes if downloading)...")
    qdrant_service.preload_model()

    # Gemini 
    gemini_service = GeminiService(settings)
    gemini_service.initialize()

    # Text Restoration Service (Groq)
    if hasattr(settings, 'groq_api_key') and settings.groq_api_key:
        text_restoration_service = TextRestorationService(api_key=settings.groq_api_key)
        logger.info("Text Restoration Service initialized with Groq API")
    else:
        logger.warning("GROQ_API_KEY not configured. Text restoration will be unavailable.")

    logger.info(" %s v%s started", settings.app_name, settings.app_version)

    yield

    # Shutdown
    qdrant_service.disconnect()
    logger.info("Application shutdown complete")


# FastAPI application

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Production RAG backend for electoral knowledge management. "
        "Provides hybrid semantic search and grounded AI chat "
        "over Arabic electoral documents."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
if "*" in settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=".*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Routes

@app.post(
    "/api/v1/search",
    response_model=SearchResponse,
    summary="Hybrid semantic search",
    tags=["Research Library"],
)
def search(request: SearchRequest):
    try:
        results = qdrant_service.hybrid_search(
            query=request.query,
            top_k=request.top_k,
            alpha=request.alpha,
            language_filter=request.language_filter,
            source_filter=request.source_filter,
        )
        return SearchResponse(
            query=request.query,
            total_results=len(results),
            results=results,
        )
    except Exception as e:
        logger.exception("Search failed for query: %s", request.query)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.post(
    "/api/v1/chat",
    response_model=ChatResponse,
    summary="Grounded RAG chat",
    tags=["Knowledge Assistant"],
)
def chat(request: ChatRequest):

    if not gemini_service or not gemini_service.is_available:
        raise HTTPException(
            status_code=503,
            detail="Chat service unavailable. GEMINI_API_KEY may not be configured.",
        )

    try:
        # Step 1: Retrieve grounded context
        chunks = qdrant_service.retrieve_context(
            query=request.query,
            top_k=request.top_k,
        )

        # Step 2-3: Generate grounded answer
        answer, citations, is_grounded = gemini_service.generate_answer(
            query=request.query,
            chunks=chunks,
            history=request.history if request.history else None,
        )

        return ChatResponse(
            answer=answer,
            citations=citations,
            grounded=is_grounded,
            context_used=len(chunks),
        )

    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.exception("Chat failed for query: %s", request.query)
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


@app.post(
    "/api/v1/chat/stream",
    summary="Streaming grounded RAG chat (SSE)",
    tags=["Knowledge Assistant"],
)
def chat_stream(request: ChatRequest):

    if not gemini_service or not gemini_service.is_available:
        raise HTTPException(
            status_code=503,
            detail="Chat service unavailable. GEMINI_API_KEY may not be configured.",
        )

    try:
        chunks = qdrant_service.retrieve_context(
            query=request.query,
            top_k=request.top_k,
        )

        return StreamingResponse(
            gemini_service.generate_answer_stream(
                query=request.query,
                chunks=chunks,
                history=request.history if request.history else None,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    except Exception as e:
        logger.exception("Stream chat failed for query: %s", request.query)
        raise HTTPException(status_code=500, detail=f"Stream failed: {str(e)}")


@app.post(
    "/api/v1/restore-text",
    response_model=TextRestorationResponse,
    summary="Restore and correct distorted text with AI",
    tags=["Text Restoration"],
)
async def restore_text(request: TextRestorationRequest):
    
    # Validate service availability
    if not text_restoration_service:
        raise HTTPException(
            status_code=503,
            detail="Text restoration service unavailable. GROQ_API_KEY may not be configured.",
        )
    
    try:
        # Perform text restoration with fallback strategy
        restored_text, model_used = text_restoration_service.restore_text(
            distorted_text=request.text
        )
        
        # Check if restoration succeeded
        if not restored_text:
            logger.error("Text restoration failed: all models exhausted")
            raise HTTPException(
                status_code=502,
                detail="Text restoration failed: all models exhausted. Please try again later.",
            )
        
        logger.info(
            "Text restoration successful using model %s (input: %d chars, output: %d chars)",
            model_used,
            len(request.text),
            len(restored_text),
        )
        
        return TextRestorationResponse(
            original_text=request.text,
            restored_text=restored_text,
            status="success",
            model_used=model_used,
        )
        
    except ValueError as e:
        # Input validation error
        logger.warning("Text restoration validation error: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Text restoration failed for input of %d characters", len(request.text))
        raise HTTPException(
            status_code=500,
            detail=f"Text restoration failed: {str(e)}",
        )


@app.get(
    "/api/v1/health",
    response_model=HealthResponse,
    summary="Health check",
    tags=["System"],
)
def health():
    """System health check with Qdrant collection statistics."""
    try:
        info = qdrant_service.get_collection_info()
        return HealthResponse(
            status="healthy",
            version=settings.app_version,
            collection=CollectionStats(**info),
        )
    except Exception as e:
        logger.exception("Health check failed")
        return HealthResponse(
            status=f"degraded: {str(e)}",
            version=settings.app_version,
        )
