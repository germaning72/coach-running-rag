"""Prueba del flujo completo con Qdrant en memoria y embeddings falsos (sin claves de API)."""
import hashlib
from dataclasses import replace

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app import api, profiles, retriever
from app.config import settings

DIM = 256


def fake_embed(texts):
    """Vector determinista por palabras clave: suficiente para probar el flujo."""
    vectors = []
    for t in texts:
        v = [0.0] * DIM
        for word in t.lower().split():
            v[int(hashlib.md5(word.encode()).hexdigest(), 16) % DIM] += 1.0
        vectors.append(v)
    return vectors


def test_ask_end_to_end(tmp_path, monkeypatch):
    test_settings = replace(settings, collection="test", min_score=0.0,
                            db_path=str(tmp_path / "p.db"))
    client = QdrantClient(":memory:")
    client.create_collection("test", vectors_config=VectorParams(size=DIM, distance=Distance.COSINE))
    docs = [
        {"text": "calentamiento caminata movilidad", "source": "tecnica.md", "chunk_index": 0},
        {"text": "zapatillas cambiar kilómetros", "source": "lesiones.md", "chunk_index": 0},
    ]
    client.upsert("test", points=[
        PointStruct(id=i, vector=v, payload=d)
        for i, (d, v) in enumerate(zip(docs, fake_embed([d["text"] for d in docs])))
    ])

    monkeypatch.setattr(retriever, "settings", test_settings)
    monkeypatch.setattr(retriever, "_client", client)
    monkeypatch.setattr(retriever, "embed", fake_embed)
    monkeypatch.setattr(profiles, "settings", test_settings)

    captured = {}

    def fake_generate(question, chunks, profile):
        captured.update(chunks=chunks, profile=profile)
        return "respuesta de prueba"

    monkeypatch.setattr(api.llm, "generate", fake_generate)

    http = TestClient(api.app)
    r = http.put("/profile/u1", json={"level": "principiante", "goal": "5K", "days_per_week": 3})
    assert r.status_code == 200

    r = http.post("/ask", json={"user_id": "u1", "question": "calentamiento antes de correr"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "respuesta de prueba"
    assert body["sources"][0]["source"] == "tecnica.md"
    assert captured["profile"]["level"] == "principiante"

    r = http.put("/profile/u1", json={"level": "experto", "goal": "5K", "days_per_week": 3})
    assert r.status_code == 422
