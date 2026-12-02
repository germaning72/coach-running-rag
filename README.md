# Coach Running RAG

[![Pruebas](https://github.com/germaning72/coach-running-rag/actions/workflows/tests.yml/badge.svg)](https://github.com/germaning72/coach-running-rag/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-base%20vectorial-DC244C)
![Telegram](https://img.shields.io/badge/Telegram-bot-26A5E4?logo=telegram&logoColor=white)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-green.svg)](LICENSE)

Coach virtual de running en Telegram que responde preguntas de entrenamiento usando **RAG (Retrieval-Augmented Generation)**: antes de contestar, busca en una base de documentos propia y genera la respuesta a partir de esa información, citando las fuentes y adaptándola al perfil del corredor.

> Proyecto de portafolio. Las respuestas son informativas y no reemplazan a un entrenador ni a un profesional de la salud.

## Ejemplo

```text
Usuario:  /perfil principiante 3 correr mis primeros 5K
Bot:      Perfil guardado: principiante, 3 días por semana, objetivo: correr mis primeros 5K

Usuario:  ¿Cómo debo calentar antes de correr?
Bot:      Para tu nivel (principiante, objetivo 5K, 3 días por semana) un calentamiento
          sencillo de 8 a 10 minutos es suficiente:
          1. Caminata rápida o trote muy suave (5 min) para subir la temperatura muscular.
          2. Movilidad dinámica (unos 2 min): círculos de tobillo, balanceos de pierna...
          3. 2 o 3 progresiones de 15 a 20 segundos, con caminata entre cada una.
          ...
          Fuentes: tecnica_y_calentamiento.md
```

## Tecnologías

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.11+ |
| API | FastAPI + Uvicorn |
| Base vectorial | Qdrant (modo local en disco, o servidor) |
| Embeddings | `openai/text-embedding-3-small` vía OpenRouter (1536 dimensiones) |
| LLM | `anthropic/claude-haiku-5.5` vía OpenRouter (configurable) |
| Perfiles | SQLite |
| Interfaz | Telegram (`python-telegram-bot`) |
| Pruebas | pytest + GitHub Actions |

## Resultados

- **Evaluación de la búsqueda:** el documento correcto aparece entre los 5 primeros resultados en **9 de 10** preguntas de prueba (hit rate@5 = 90 %, MRR = 0.90).
- **Pruebas automáticas:** 9 pruebas, sin claves de API (usan Qdrant en memoria y embeddings simulados). Se ejecutan en cada push.

## Documentación

| Documento | Contenido |
|---|---|
| [Arquitectura](docs/arquitectura.md) | Componentes, flujo de datos, rutas de almacenamiento, API y configuración |
| [Requerimientos](docs/requerimientos.md) | Requerimientos funcionales y técnicos, riesgos y hoja de ruta |
| [Guía de documentos](docs/guia-documentos.md) | Formato óptimo de los documentos que alimentan al bot y cómo actualizarlos |

## ¿Qué problema resuelve RAG?

Un LLM por sí solo responde con lo que aprendió en su entrenamiento: no conoce tus documentos, puede estar desactualizado y, cuando no sabe algo, a veces lo inventa. RAG agrega un paso previo:

1. **Recuperar:** busca los fragmentos de tus documentos más relacionados con la pregunta.
2. **Aumentar:** le entrega esos fragmentos al LLM como contexto.
3. **Generar:** el LLM responde basándose en ese contexto y cita de dónde sacó la información.

Así las respuestas se basan en una fuente controlada y verificable, y para actualizar el conocimiento basta con agregar documentos, sin reentrenar el modelo.

## Arquitectura

```mermaid
flowchart LR
    subgraph Consulta["Consulta (tiempo real)"]
        U[Usuario en Telegram] --> B[Bot de Telegram]
        B --> API[API FastAPI]
        API --> Q[(Qdrant<br/>base vectorial)]
        API --> P[(SQLite<br/>perfil usuario)]
        API --> LLM[LLM vía OpenRouter]
        LLM --> API
        API --> B
    end
    subgraph Ingesta["Ingesta (automática al arrancar si la base está vacía)"]
        D[Documentos<br/>PDF / MD / TXT] --> C[Chunking]
        C --> E[Embeddings]
        E --> Q
    end
```

| Componente | Archivo | Qué hace |
|---|---|---|
| Chunking | `app/chunking.py` | Lee PDF/MD/TXT y los divide en fragmentos de ~1500 caracteres con solapamiento |
| Embeddings | `app/embeddings.py` | Convierte texto en vectores con `text-embedding-3-small` (vía OpenRouter) |
| Ingesta | `app/ingest.py` | Documentos → chunks → embeddings → Qdrant |
| Recuperación | `app/retriever.py` | Busca los chunks más similares a la pregunta (similitud coseno) |
| Perfil | `app/profiles.py` | Guarda nivel, objetivo y días disponibles del usuario |
| Generación | `app/llm.py` | Arma el prompt (perfil + contexto + pregunta) y llama al LLM |
| API | `app/api.py` | Endpoints `/ask` y `/profile` |
| Bot | `app/telegram_bot.py` | Interfaz de chat en Telegram |
| Evaluación | `eval/run_eval.py` | Mide si la búsqueda encuentra el documento correcto |

## Cómo funciona una pregunta, paso a paso

1. El usuario escribe en Telegram: *"Soy principiante, ¿cómo preparo mis primeros 5K?"*
2. El bot envía la pregunta a `POST /ask`.
3. La API convierte la pregunta en un vector y busca en Qdrant los 5 fragmentos más parecidos. Descarta los que tienen una similitud menor a `MIN_SCORE`.
4. Carga el perfil del usuario desde SQLite.
5. Construye un prompt con el perfil, los fragmentos (con el nombre de su archivo) y la pregunta. El prompt de sistema le indica al modelo que responda solo con ese contexto y que cite las fuentes.
6. El LLM genera la respuesta y el bot la envía al chat.

## Requisitos

- Python 3.11 o superior (Docker es opcional)
- Una clave de [OpenRouter](https://openrouter.ai/keys): con ella se usan tanto el LLM (`anthropic/claude-haiku-5.5`) como los embeddings (`openai/text-embedding-3-small`). También se puede usar OpenAI o Anthropic directamente cambiando `LLM_PROVIDER` y `EMBEDDING_PROVIDER` en el `.env`
- Un bot de Telegram: habla con [@BotFather](https://t.me/BotFather), usa `/newbot` y copia el token

## Puesta en marcha (sin Docker)

Qdrant corre en **modo local**: dentro del mismo proceso de Python, guardando los vectores en la carpeta `qdrant_data/`. No hace falta instalar ningún servidor.

**En Windows (doble clic):**

1. `instalar.bat`: crea el entorno virtual, instala las dependencias y crea el `.env`.
2. Completa `OPENROUTER_API_KEY` y `TELEGRAM_BOT_TOKEN` en el `.env`.
3. `iniciar.bat`: abre la API y el bot en dos ventanas.

**En cualquier sistema (terminal):**

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # y completa las claves

uvicorn app.api:app --port 8000 # terminal 1: la API (indexa los documentos al arrancar)
python -m app.telegram_bot      # terminal 2: el bot
```

Luego abre tu bot en Telegram y escribe `/start`. Documentación interactiva de la API: http://localhost:8000/docs

> **Modo local de Qdrant:** solo un proceso puede abrir `qdrant_data/` a la vez. La ingesta manual (`python -m app.ingest`) y la evaluación se corren con la API detenida. El bot no abre Qdrant (solo llama a la API), así que puede correr junto a ella.

## Puesta en marcha con Docker (opcional)

Con Docker, Qdrant corre como servidor aparte (la API se conecta por `QDRANT_URL`):

```bash
cp .env.example .env            # y completa las claves
docker compose up -d            # la API indexa los documentos al arrancar
```

Panel de Qdrant (para ver los vectores): http://localhost:6333/dashboard

### Probar sin Telegram

```bash
curl -X PUT http://localhost:8000/profile/demo \
  -H "Content-Type: application/json" \
  -d '{"level": "principiante", "goal": "correr 5K", "days_per_week": 3}'

curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"user_id": "demo", "question": "¿Cómo debo calentar antes de correr?"}'
```

## Comandos del bot

| Comando | Ejemplo |
|---|---|
| `/start` o `/ayuda` | Muestra las instrucciones |
| `/perfil <nivel> <días> <objetivo>` | `/perfil principiante 3 correr mis primeros 5K` |
| Cualquier texto | `¿Qué ejercicios de fuerza me recomiendas?` |

## Agregar tus propios documentos

Copia archivos PDF, Markdown o TXT en `data/docs/` y vuelve a correr la ingesta. El formato recomendado es Markdown; la [guía de documentos](docs/guia-documentos.md) explica cómo escribirlos para obtener mejores respuestas.

```bash
python -m app.ingest --reset                              # sin Docker (con la API detenida)
docker compose run --rm api python -m app.ingest --reset  # con Docker
```

Los documentos incluidos son ejemplos escritos para este proyecto.

## Evaluación y pruebas

```bash
# Pruebas unitarias y del flujo completo (no requieren claves de API)
pytest

# Calidad de la recuperación sobre 10 preguntas de prueba (requiere la clave de OpenRouter)
python -m eval.run_eval                              # sin Docker (con la API detenida)
docker compose run --rm api python -m eval.run_eval  # con Docker
```

La evaluación reporta:

- **Hit rate@5:** porcentaje de preguntas en las que el documento correcto aparece entre los 5 primeros resultados.
- **MRR (Mean Reciprocal Rank):** qué tan arriba aparece en promedio; 1.0 significa que siempre sale primero.

## Decisiones de diseño

- **Python:** tiene el ecosistema más completo para LLM y bases vectoriales, y permite iterar rápido.
- **Pipeline escrito a mano, sin LangChain ni LlamaIndex:** cada paso del RAG es visible y fácil de explicar.
- **Qdrant:** base vectorial open source. Su modo local permite correr el proyecto solo con Python; para producción se puede pasar a un servidor (Docker o Qdrant Cloud) cambiando únicamente `QDRANT_URL`.
- **OpenRouter:** una sola clave da acceso al LLM y a los embeddings, y permite cambiar de modelo editando el `.env`.
- **Chunking por párrafos con solapamiento:** evita cortar ideas a la mitad y conserva contexto entre fragmentos.
- **Umbral de similitud (`MIN_SCORE`):** si no hay información relevante, el modelo lo dice en lugar de inventar.
- **IDs deterministas en la ingesta:** volver a indexar actualiza los fragmentos en vez de duplicarlos.

## Trabajo futuro

- Integración con WhatsApp (requiere la API de WhatsApp Business de Meta).
- Búsqueda híbrida (vectores + BM25) y reranking para mejorar la recuperación.
- Herramientas externas que el LLM pueda llamar: clima, rutas o lugares para correr, eventos.
- Registro de entrenamientos y métricas del usuario.
- Más deportes (natación, tenis, básquet) con colecciones separadas.

## Estructura

```
coach-running-rag/
├── app/
│   ├── api.py
│   ├── chunking.py
│   ├── config.py
│   ├── embeddings.py
│   ├── ingest.py
│   ├── llm.py
│   ├── profiles.py
│   ├── retriever.py
│   ├── telegram_bot.py
│   └── vectorstore.py      # conexión a Qdrant (modo local o servidor)
├── data/docs/              # documentos de ejemplo
├── docs/                   # documentación técnica
├── eval/                   # preguntas de prueba y script de evaluación
├── tests/                  # pruebas con pytest
├── .github/workflows/      # pruebas automáticas en GitHub Actions
├── instalar.bat            # Windows: instala dependencias
├── iniciar.bat             # Windows: inicia la API y el bot
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Licencia

[MIT](LICENSE). Los documentos de `data/docs/` son ejemplos escritos para este proyecto.
