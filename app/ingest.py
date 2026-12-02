"""Ingesta: documentos -> chunks -> embeddings -> Qdrant.

Uso (con la API detenida si usas el modo local de Qdrant):
    python -m app.ingest           # indexa (o actualiza) los documentos
    python -m app.ingest --reset   # borra la colección y la vuelve a crear

La API también ejecuta la ingesta sola al arrancar si la colección está vacía.
"""
import argparse
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.chunking import load_chunks
from app.config import settings
from app.embeddings import embed
from app.vectorstore import get_client


def ensure_collection(client: QdrantClient, reset: bool = False) -> None:
    exists = client.collection_exists(settings.collection)
    if exists and reset:
        client.delete_collection(settings.collection)
        exists = False
    if not exists:
        client.create_collection(
            collection_name=settings.collection,
            vectors_config=VectorParams(size=settings.embedding_dim, distance=Distance.COSINE),
        )


def ingest(reset: bool = False) -> int:
    """Indexa los documentos de DOCS_DIR. Devuelve cuántos vectores guardó."""
    chunks = load_chunks(settings.docs_dir, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        print(f"No se encontraron documentos en {settings.docs_dir}")
        return 0
    print(f"{len(chunks)} chunks de {len({c['source'] for c in chunks})} documentos")

    vectors = embed([c["text"] for c in chunks])

    client = get_client()
    ensure_collection(client, reset=reset)

    # ID determinista (archivo + posición): volver a ingestar sobrescribe en vez de duplicar
    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{c['source']}#{c['chunk_index']}")),
            vector=v,
            payload=c,
        )
        for c, v in zip(chunks, vectors)
    ]
    client.upsert(collection_name=settings.collection, points=points)
    print(f"Listo: {len(points)} vectores guardados en '{settings.collection}'")
    return len(points)


def ingest_if_empty() -> None:
    """Indexa solo si la colección no existe o no tiene vectores (para el arranque de la API)."""
    client = get_client()
    if client.collection_exists(settings.collection) and client.count(settings.collection).count:
        return
    print("La colección está vacía: indexando documentos...")
    ingest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexa documentos en Qdrant")
    parser.add_argument("--reset", action="store_true", help="recrear la colección desde cero")
    args = parser.parse_args()
    ingest(reset=args.reset)


if __name__ == "__main__":
    main()
