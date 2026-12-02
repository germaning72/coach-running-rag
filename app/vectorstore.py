"""Conexión a Qdrant, compartida por la ingesta y la recuperación.

Dos modos:
  - Local (por defecto, sin Docker): si QDRANT_URL está vacío, Qdrant corre dentro
    del propio proceso de Python y guarda los vectores en la carpeta QDRANT_PATH.
    Limitación: solo un proceso puede abrir la carpeta a la vez (la API o la ingesta).
  - Servidor: si QDRANT_URL tiene valor (Docker, Qdrant Cloud...), se conecta por HTTP.
"""
import atexit

from qdrant_client import QdrantClient

from app.config import settings

_client: QdrantClient | None = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        if settings.qdrant_url:
            _client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
        else:
            _client = QdrantClient(path=settings.qdrant_path)
            # Cierra la carpeta de forma ordenada al salir (evita avisos al apagar Python)
            atexit.register(_client.close)
    return _client
