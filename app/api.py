"""API REST del coach: une recuperación, perfil y generación.

Ejecutar en local:
    uvicorn app.api:app --reload
Documentación interactiva en http://localhost:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import llm, profiles, retriever
from app.ingest import ingest_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    ingest_if_empty()  # primera vez: indexa los documentos sin pasos manuales
    yield


app = FastAPI(title="Coach Running RAG", version="1.0.0", lifespan=lifespan)


class AskRequest(BaseModel):
    user_id: str = Field(..., examples=["12345"])
    question: str = Field(..., min_length=3, examples=["¿Cómo preparo mis primeros 5K?"])


class Source(BaseModel):
    source: str
    score: float


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


class ProfileRequest(BaseModel):
    level: str = Field(..., examples=["principiante"])
    goal: str = Field(..., examples=["correr 5K"])
    days_per_week: int = Field(..., ge=1, le=7, examples=[3])


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    chunks = retriever.search(req.question)                 # 1. recuperar
    profile = profiles.get_profile(req.user_id)             # 2. personalizar
    answer = llm.generate(req.question, chunks, profile)    # 3. generar
    sources: dict[str, float] = {}
    for c in chunks:  # vienen ordenados por puntaje: se queda el mejor de cada archivo
        sources.setdefault(c["source"], c["score"])
    return AskResponse(
        answer=answer,
        sources=[Source(source=s, score=sc) for s, sc in sources.items()],
    )


@app.put("/profile/{user_id}")
def put_profile(user_id: str, req: ProfileRequest) -> dict:
    try:
        return profiles.save_profile(user_id, req.level, req.goal, req.days_per_week)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/profile/{user_id}")
def read_profile(user_id: str) -> dict:
    profile = profiles.get_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    return profile
