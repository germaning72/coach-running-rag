"""Evaluación de la recuperación (retrieval).

Para cada pregunta de prueba, comprueba si el documento esperado aparece entre
los resultados que devuelve Qdrant. Mide dos cosas:
  - Hit rate @k: % de preguntas cuyo documento correcto está en el top-k.
  - MRR: qué tan arriba aparece en promedio (1.0 = siempre en primer lugar).

No llama al LLM, así que es barato y rápido.

Uso:
    python -m eval.run_eval
"""
import json
from pathlib import Path

from app.retriever import search

K = 5


def main() -> None:
    cases = json.loads((Path(__file__).parent / "preguntas.json").read_text(encoding="utf-8"))
    hits, reciprocal_ranks = 0, []

    for case in cases:
        results = search(case["pregunta"], top_k=K)
        sources = [r["source"] for r in results]
        rank = sources.index(case["fuente_esperada"]) + 1 if case["fuente_esperada"] in sources else None
        hits += rank is not None
        reciprocal_ranks.append(1 / rank if rank else 0.0)
        mark = f"OK (posición {rank})" if rank else "FALLA"
        print(f"[{mark}] {case['pregunta']}")

    n = len(cases)
    print(f"\nHit rate@{K}: {hits}/{n} = {hits / n:.0%}")
    print(f"MRR: {sum(reciprocal_ranks) / n:.2f}")


if __name__ == "__main__":
    main()
