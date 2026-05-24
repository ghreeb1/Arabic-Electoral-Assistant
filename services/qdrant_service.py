from __future__ import annotations
import logging

from services.text_cleaner import clean_arabic_text
from typing import Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    FieldCondition,
    MatchValue,
    Filter,
)

from config import Settings
from schemas import RetrievedChunk

logger = logging.getLogger(__name__)


class QdrantService:

    def __init__(self, settings: Settings):
        self._settings = settings
        self._client: Optional[QdrantClient] = None
        self._embed_model = None

    # Lifecycle

    def connect(self) -> None:

        mode = self._settings.qdrant_mode

        try:
            if mode == "memory":
                self._client = QdrantClient(":memory:")
            elif mode == "remote":
                if not self._settings.qdrant_remote_url or not self._settings.qdrant_api_key:
                    raise ValueError("qdrant_remote_url and qdrant_api_key must be set for remote mode.")
                self._client = QdrantClient(
                    url=self._settings.qdrant_remote_url,
                    api_key=self._settings.qdrant_api_key,
                    timeout=20,
                )
            else:
                raise ValueError(f"Unsupported qdrant_mode: {mode!r}. Valid options: 'memory', 'remote'")

            logger.info("Qdrant client connected (mode=%s)", mode)
        except Exception as e:
            logger.error("Failed to initialize Qdrant client: %s", e)
            raise RuntimeError(f"Qdrant connection failed: {e}") from e

    def disconnect(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            logger.info("Qdrant client disconnected")

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            raise RuntimeError("QdrantService is not connected. Call connect() first.")
        return self._client

    # Embedding model (lazy)

    def preload_model(self) -> None:

        self._get_embed_model()

    def _get_embed_model(self):

        if self._embed_model is None:
            logger.info("Initializing InferenceClient for model: %s", self._settings.embedding_model_name)
            from huggingface_hub import InferenceClient

            self._embed_model = InferenceClient(
                token=self._settings.hf_token
            )
            logger.info("InferenceClient initialized successfully")
        return self._embed_model

    def _embed_query(self, text: str) -> dict:
      
        client = self._get_embed_model()
        
        try:
            response = client.feature_extraction(
                text=text,
                model=self._settings.embedding_model_name,
            )
            
            # Safely convert response to a standard list of floats
            if hasattr(response, "tolist"):
                dense_vec = response.tolist()
            else:
                dense_vec = response
                
            if isinstance(dense_vec, list) and len(dense_vec) > 0 and isinstance(dense_vec[0], list):
                dense_vec = dense_vec[0]
                
            return [float(v) for v in dense_vec]
        except Exception as e:
            logger.error("Failed to generate embedding from Hugging Face API: %s", e)
            raise RuntimeError(f"Embedding generation failed: {e}") from e

    # Hybrid retrieval

    def _build_filter(
        self,
        language: Optional[str] = None,
        source_file: Optional[str] = None,
    ) -> Optional[Filter]:
        """Build a Qdrant filter from optional constraints."""
        conditions = []
        if language:
            conditions.append(
                FieldCondition(key="language", match=MatchValue(value=language))
            )
        if source_file:
            conditions.append(
                FieldCondition(key="source_file", match=MatchValue(value=source_file))
            )
        return Filter(must=conditions) if conditions else None

    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        alpha: float = 0.7,
        language_filter: Optional[str] = None,
        source_filter: Optional[str] = None,
    ) -> list[RetrievedChunk]:

        dense_vector = self._embed_query(query)
        qdrant_filter = self._build_filter(language_filter, source_filter)

        try:
            results = self.client.query_points(
                collection_name=self._settings.qdrant_collection_name,
                query=dense_vector,
                query_filter=qdrant_filter,
                limit=top_k,
            )

            return [self._point_to_chunk(point) for point in results.points]
        except Exception as e:
            logger.error("Failed to query Qdrant points: %s", e)
            raise RuntimeError(f"Qdrant search failed: {e}") from e

    def retrieve_context(
        self,
        query: str,
        top_k: int = 7,
    ) -> list[RetrievedChunk]:

        return self.hybrid_search(query=query, top_k=top_k)

    # Collection info

    def get_collection_info(self) -> dict:

        info = self.client.get_collection(self._settings.qdrant_collection_name)
        return {
            "collection_name": self._settings.qdrant_collection_name,
            "points_count": info.points_count,
            "status": info.status.value,
        }


    # Internal helpers

    @staticmethod
    def _point_to_chunk(point) -> RetrievedChunk:

        payload = point.payload
        raw_text = payload.get("text") or payload.get("chunk_text", "")
        return RetrievedChunk(
            snippet=clean_arabic_text(raw_text),
            source_file=payload.get("source_file", "unknown"),
            page_number=int(payload.get("page_number", 0)),
            section=payload.get("section"),
            language=payload.get("language", "ar"),
            score=round(point.score, 4),
            chunk_id=str(payload.get("chunk_id", "")),
        )
