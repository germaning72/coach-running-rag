"""Convierte texto en vectores (embeddings) vía OpenRouter u OpenAI."""
from openai import OpenAI

from app.config import settings

_client: OpenAI | None = None


def openrouter_client() -> OpenAI:
    """Cliente de OpenAI apuntando a OpenRouter (misma API, otra URL y otra clave)."""
    if not settings.openrouter_api_key:
        raise RuntimeError("Falta OPENROUTER_API_KEY en el archivo .env")
    return OpenAI(
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        default_headers={"X-Title": "Coach Running RAG"},
    )


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        if settings.embedding_provider == "openrouter":
            _client = openrouter_client()
        elif settings.embedding_provider == "openai":
            _client = OpenAI(api_key=settings.openai_api_key)
        else:
            raise ValueError(f"EMBEDDING_PROVIDER no soportado: {settings.embedding_provider}")
    return _client


def embed(texts: list[str], batch_size: int = 64) -> list[list[float]]:
    """Devuelve un vector por cada texto, procesando en lotes."""
    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = _get_client().embeddings.create(model=settings.embedding_model, input=batch)
        vectors.extend(item.embedding for item in response.data)
    return vectors
