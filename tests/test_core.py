"""Pruebas que no requieren claves de API ni servicios externos."""
from pathlib import Path

import pytest

from app.chunking import chunk_text, load_chunks
from app.llm import build_prompt

DOCS = Path(__file__).resolve().parent.parent / "data" / "docs"


def test_chunks_respetan_tamano_maximo():
    text = "\n\n".join(f"Párrafo {i}. " + "texto " * 60 for i in range(30))
    chunks = chunk_text(text, max_chars=500, overlap=100)
    assert len(chunks) > 1
    assert all(len(c) <= 500 for c in chunks)


def test_parrafo_largo_se_divide():
    chunks = chunk_text("a" * 2000, max_chars=500, overlap=100)
    assert all(len(c) <= 500 for c in chunks)
    assert len(chunks) >= 4


def test_overlap_invalido():
    with pytest.raises(ValueError):
        chunk_text("hola", max_chars=100, overlap=100)


def test_texto_vacio():
    assert chunk_text("   \n\n  ") == []


def test_documentos_de_ejemplo_se_cargan():
    chunks = load_chunks(str(DOCS), max_chars=1500, overlap=200)
    sources = {c["source"] for c in chunks}
    assert {"plan_5k_principiantes.md", "tecnica_y_calentamiento.md",
            "recuperacion_y_lesiones.md"} <= sources


def test_prompt_incluye_perfil_contexto_y_pregunta():
    prompt = build_prompt(
        "¿Cómo caliento?",
        [{"text": "Camina 5 minutos.", "source": "tecnica.md", "score": 0.8}],
        {"level": "principiante", "goal": "5K", "days_per_week": 3},
    )
    assert "principiante" in prompt
    assert "[tecnica.md]" in prompt
    assert "¿Cómo caliento?" in prompt


def test_prompt_sin_contexto_ni_perfil():
    prompt = build_prompt("¿Pregunta?", [], None)
    assert "Sin perfil registrado" in prompt
    assert "No se encontró información relevante" in prompt


def test_perfil_sqlite(tmp_path, monkeypatch):
    from dataclasses import replace

    from app import profiles
    from app.config import settings

    monkeypatch.setattr(profiles, "settings", replace(settings, db_path=str(tmp_path / "t.db")))
    profiles.save_profile("u1", "Principiante", "5K", 3)
    assert profiles.get_profile("u1")["level"] == "principiante"
    assert profiles.get_profile("nadie") is None
    with pytest.raises(ValueError):
        profiles.save_profile("u1", "experto", "5K", 3)
