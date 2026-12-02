"""Recuperación: busca en Qdrant los chunks más parecidos a la pregunta."""
from qdrant_client import QdrantClient

from app import vectorstore
from app.config import settings
from app.embeddings import embed

_client: QdrantClient | None = None


def _get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = vectorstore.get_client()
    return _client


def search(question: str, top_k: int | None = None) -> list[dict]:
    """Devuelve los chunks más relevantes con su fuente y puntaje de similitud.

    Se descartan los que no superan MIN_SCORE: si nada es relevante,
    es mejor que el LLM diga "no lo sé" a que invente.
    """
    vector = embed([question])[0]
    result = _get_client().query_points(
        collection_name=settings.collection,
        query=vector,
        limit=top_k or settings.top_k,
        with_payload=True,
    )
    return [
        {"text": p.payload["text"], "source": p.payload["source"], "score": round(p.score, 3)}
        for p in result.points
        if p.score >= settings.min_score
    ]
