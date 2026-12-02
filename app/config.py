"""Configuración central, leída desde variables de entorno (.env)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    # Proveedor del LLM: "openrouter" (por defecto), "anthropic" u "openai"
    llm_provider: str = os.getenv("LLM_PROVIDER", "openrouter")
    llm_model: str = os.getenv("LLM_MODEL", "anthropic/claude-haiku-5.5")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # OpenRouter: una sola clave para el LLM y los embeddings (API compatible con OpenAI)
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_base_url: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

    # Embeddings: "openrouter" (por defecto) u "openai".
    # text-embedding-3-small genera vectores de 1536 dimensiones.
    # En OpenRouter el modelo lleva prefijo de proveedor: "openai/text-embedding-3-small".
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "openrouter")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "openai/text-embedding-3-small")
    embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "1536"))

    # Base vectorial. Sin QDRANT_URL se usa el modo local (carpeta en disco, sin Docker).
    qdrant_url: str = os.getenv("QDRANT_URL", "")
    qdrant_api_key: str = os.getenv("QDRANT_API_KEY", "")
    qdrant_path: str = os.getenv("QDRANT_PATH", "qdrant_data")
    collection: str = os.getenv("QDRANT_COLLECTION", "running_docs")

    # Recuperación
    top_k: int = int(os.getenv("TOP_K", "5"))
    min_score: float = float(os.getenv("MIN_SCORE", "0.30"))

    # Chunking
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1500"))  # caracteres (~400 tokens)
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "200"))

    # Rutas y servicios
    docs_dir: str = os.getenv("DOCS_DIR", "data/docs")
    db_path: str = os.getenv("DB_PATH", "profiles.db")
    api_url: str = os.getenv("API_URL", "http://localhost:8000")
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")


settings = Settings()
