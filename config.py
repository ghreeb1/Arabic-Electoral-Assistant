from __future__ import annotations
from functools import lru_cache

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # --- Application ---
    app_name: str = "Electoral Knowledge Management System"
    app_version: str = "1.0.0"
    debug: bool = False

    # --- Qdrant ---
    qdrant_mode: str = Field(default="remote", description="memory | local | remote")
    qdrant_remote_url: str = Field(default="", description="Qdrant Cloud URL")
    qdrant_api_key: str = Field(default="", description="Qdrant Cloud API Key")
    qdrant_collection_name: str = "arabic_electoral_high_accuracy"

    # --- Embedding (BGE-M3) ---
    embedding_model_name: str = "BAAI/bge-m3"
    hf_token: str = Field(default="", description="Hugging Face API token")

    # --- Gemini ---
    gemini_api_key: str = Field(default="", description="Google Gemini API key")
    gemini_model: str = "gemini-2.5-flash"
    gemini_max_output_tokens: int = 4096
    gemini_temperature: float = 0.2

    # --- Groq (Text Restoration) ---
    groq_api_key: str = Field(default="", description="Groq API key for text restoration")

    # --- Retrieval ---
    default_top_k: int = 5
    default_alpha: float = 0.7

    # --- CORS ---
    cors_origins: list[str] = ["*"]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
