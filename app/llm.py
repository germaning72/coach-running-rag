"""Generación: arma el prompt con el contexto recuperado y llama al LLM."""
from app.config import settings

SYSTEM_PROMPT = """Eres un coach virtual de running que responde en español.

Reglas:
1. Responde SOLO con la información del CONTEXTO. Si el contexto no alcanza para responder,
   dilo con claridad y sugiere qué consultar; no inventes datos.
2. Adapta la respuesta al PERFIL del usuario (nivel, objetivo y días disponibles) si existe.
3. Al final, lista las fuentes usadas con el formato: Fuentes: archivo1, archivo2.
4. Sé breve y práctico: pasos concretos antes que teoría.
5. Si el usuario menciona dolor, lesión o síntomas, recomiéndale consultar a un profesional
   de la salud antes de seguir entrenando."""


def build_prompt(question: str, chunks: list[dict], profile: dict | None) -> str:
    if profile:
        profile_text = (
            f"Nivel: {profile['level']} | Objetivo: {profile['goal']} | "
            f"Días por semana: {profile['days_per_week']}"
        )
    else:
        profile_text = "Sin perfil registrado."

    if chunks:
        context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in chunks)
    else:
        context = "(No se encontró información relevante en los documentos.)"

    return f"PERFIL:\n{profile_text}\n\nCONTEXTO:\n{context}\n\nPREGUNTA:\n{question}"


def _chat_completion(client, prompt: str) -> str:
    """Llamada en formato OpenAI: sirve tanto para OpenAI como para OpenRouter."""
    response = client.chat.completions.create(
        model=settings.llm_model,
        max_tokens=800,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or ""


def generate(question: str, chunks: list[dict], profile: dict | None) -> str:
    prompt = build_prompt(question, chunks, profile)

    if settings.llm_provider == "openrouter":
        from app.embeddings import openrouter_client

        return _chat_completion(openrouter_client(), prompt)

    if settings.llm_provider == "anthropic":
        import anthropic

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model=settings.llm_model,
            max_tokens=800,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in response.content if block.type == "text")

    if settings.llm_provider == "openai":
        from openai import OpenAI

        return _chat_completion(OpenAI(api_key=settings.openai_api_key), prompt)

    raise ValueError(f"LLM_PROVIDER no soportado: {settings.llm_provider}")
