# Arquitectura

Este documento describe cómo está construido Coach Running RAG: sus componentes, el recorrido de los datos, dónde se guarda cada cosa y cómo se configura.

## Visión general

El sistema tiene dos flujos:

- **Ingesta:** convierte los documentos de `data/docs/` en vectores y los guarda en Qdrant. Se ejecuta automáticamente al arrancar la API si la base está vacía, o a mano con `python -m app.ingest --reset`.
- **Consulta:** se ejecuta en cada mensaje del usuario. Busca los fragmentos más relevantes, carga el perfil y genera la respuesta.

```mermaid
flowchart LR
    subgraph Consulta["Consulta, en cada mensaje"]
        U["Usuario en Telegram"] --> B["Bot<br/>telegram_bot.py"]
        B -->|"HTTP localhost:8000"| API["API FastAPI<br/>api.py"]
        API --> R["Recuperación<br/>retriever.py"]
        R --> Q[("Qdrant<br/>qdrant_data/")]
        API --> P[("SQLite<br/>profiles.db")]
        API --> G["Generación<br/>llm.py"]
        G --> OR["OpenRouter<br/>LLM"]
        R --> EM["OpenRouter<br/>embeddings"]
    end
    subgraph Ingesta["Ingesta, al arrancar o a mano"]
        D["data/docs/<br/>PDF · MD · TXT"] --> C["Fragmentación<br/>chunking.py"]
        C --> E["Embeddings<br/>embeddings.py"]
        E --> Q
    end
```

El pipeline está escrito a mano, sin LangChain ni LlamaIndex, para que cada paso del RAG sea visible.

## Componentes

| Módulo | Responsabilidad |
|---|---|
| `app/config.py` | Lee toda la configuración desde variables de entorno y el archivo `.env` |
| `app/chunking.py` | Lee PDF, MD y TXT y los divide en fragmentos de hasta 1500 caracteres, respetando párrafos y repitiendo los últimos 200 caracteres en el fragmento siguiente |
| `app/embeddings.py` | Convierte texto en vectores de 1536 dimensiones (OpenRouter u OpenAI), en lotes de 64 |
| `app/vectorstore.py` | Conexión a Qdrant: modo local (carpeta en disco) o servidor (si se define `QDRANT_URL`) |
| `app/ingest.py` | Documentos → fragmentos → vectores → Qdrant. Incluye la indexación automática cuando la base está vacía |
| `app/retriever.py` | Busca los `TOP_K` fragmentos más parecidos a la pregunta (similitud coseno) y descarta los que quedan bajo `MIN_SCORE` |
| `app/profiles.py` | Guarda y lee el perfil de cada usuario en SQLite, validando nivel y días |
| `app/llm.py` | Arma el prompt (perfil + contexto + pregunta), define las reglas del coach y llama al modelo (máximo 800 tokens de respuesta) |
| `app/api.py` | API REST que une recuperación, perfil y generación |
| `app/telegram_bot.py` | Interfaz de chat: recibe los mensajes y los reenvía a la API |
| `eval/run_eval.py` | Mide si la búsqueda encuentra el documento esperado (hit rate@5 y MRR) |

## Recorrido de una pregunta

1. El usuario escribe en Telegram: *"¿Cómo debo calentar antes de correr?"*
2. El bot envía `POST /ask` a la API con su ID de Telegram y la pregunta.
3. La API convierte la pregunta en un vector.
4. Qdrant devuelve los 5 fragmentos más parecidos; los que tienen similitud menor a `MIN_SCORE` (0.30) se descartan.
5. La API carga el perfil del usuario desde SQLite.
6. El modelo recibe las reglas del coach, el perfil, los fragmentos (con el nombre de su archivo) y la pregunta.
7. La respuesta vuelve al bot, que la envía al chat.

### Reglas del coach (prompt de sistema)

1. Responder solo con la información del contexto; si no alcanza, decirlo y no inventar.
2. Adaptar la respuesta al perfil del usuario (nivel, objetivo, días disponibles).
3. Terminar con las fuentes usadas: `Fuentes: archivo1, archivo2`.
4. Ser breve y práctico.
5. Ante dolor, lesión o síntomas, recomendar consultar a un profesional de la salud.

## Rutas y almacenamiento

```text
coach-running-rag/
├── data/docs/          ← documentos fuente que alimentan al bot
├── qdrant_data/        ← base vectorial (se genera sola, no se versiona)
├── profiles.db         ← perfiles de usuarios (se genera solo, no se versiona)
├── .env                ← claves y configuración (no se versiona)
└── eval/preguntas.json ← preguntas de prueba con su documento esperado
```

| Dato | Ruta | Variable | Lo escribe | Lo lee | En git |
|---|---|---|---|---|---|
| Documentos fuente | `data/docs/` | `DOCS_DIR` | Persona, a mano | Ingesta | Sí |
| Vectores y texto de los fragmentos | `qdrant_data/` | `QDRANT_PATH` | Ingesta | Recuperación (en cada pregunta) | No |
| Perfiles de usuarios | `profiles.db` | `DB_PATH` | API (`/perfil`) | API (`/ask`) | No |
| Claves y ajustes | `.env` | — | Persona, a mano | Todos los módulos | No |

### De dónde sale la información al responder

El bot **no lee `data/docs/` al responder**: lee la copia indexada en `qdrant_data/`, que guarda el texto de cada fragmento, su vector, el nombre del archivo y su posición. Por eso, al agregar, editar o borrar un documento hay que volver a indexar con `--reset` (ver la [guía de documentos](guia-documentos.md)).

### Modos de Qdrant

| Modo | Cuándo se usa | Detalle |
|---|---|---|
| Local | `QDRANT_URL` vacío (por defecto) | Qdrant corre dentro del proceso de Python y guarda en `QDRANT_PATH`. Solo un proceso puede abrir la carpeta a la vez: la ingesta manual y la evaluación se ejecutan con la API detenida |
| Servidor | `QDRANT_URL` con valor | Conexión por HTTP a Qdrant en Docker (`docker compose up`) o Qdrant Cloud (`QDRANT_API_KEY`) |

## API REST

Base: `http://localhost:8000`. Documentación interactiva en `/docs`.

| Método | Ruta | Entrada | Salida |
|---|---|---|---|
| GET | `/health` | — | `{"status": "ok"}` |
| POST | `/ask` | `{"user_id", "question"}` (mín. 3 caracteres) | `{"answer", "sources": [{"source", "score"}]}` |
| PUT | `/profile/{user_id}` | `{"level", "goal", "days_per_week"}` | Perfil guardado, o 422 si el nivel o los días no son válidos |
| GET | `/profile/{user_id}` | — | Perfil, o 404 |

## Comandos del bot

| Comando | Ejemplo | Efecto |
|---|---|---|
| `/start`, `/ayuda` | `/start` | Muestra instrucciones y aviso |
| `/perfil` | `/perfil principiante 3 correr mis primeros 5K` | Guarda nivel, días por semana y objetivo |
| Texto libre | `¿Qué ejercicios de fuerza me recomiendas?` | Responde con RAG |

## Configuración

Todas las variables se definen en `.env` (plantilla: `.env.example`).

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `OPENROUTER_API_KEY` | — | Clave única para el LLM y los embeddings |
| `LLM_PROVIDER` | `openrouter` | `openrouter`, `anthropic` u `openai` |
| `LLM_MODEL` | `anthropic/claude-haiku-5.5` | Modelo que redacta las respuestas |
| `EMBEDDING_PROVIDER` | `openrouter` | `openrouter` u `openai` |
| `EMBEDDING_MODEL` | `openai/text-embedding-3-small` | Modelo de embeddings |
| `EMBEDDING_DIM` | `1536` | Tamaño del vector; si cambia el modelo, ajustarlo y reindexar con `--reset` |
| `TELEGRAM_BOT_TOKEN` | — | Token del bot (de @BotFather) |
| `TOP_K` | `5` | Fragmentos recuperados por pregunta |
| `MIN_SCORE` | `0.30` | Similitud mínima para usar un fragmento |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1500` / `200` | Tamaño de fragmento y solapamiento, en caracteres |
| `QDRANT_URL` / `QDRANT_API_KEY` / `QDRANT_PATH` | vacío / vacío / `qdrant_data` | Modo de Qdrant (ver arriba) |
| `DOCS_DIR` / `DB_PATH` | `data/docs` / `profiles.db` | Carpeta de documentos y archivo de perfiles |
| `API_URL` | `http://localhost:8000` | Dirección de la API que usa el bot |

## Decisiones de diseño

- **Umbral de similitud:** si nada es relevante, es mejor que el modelo diga "no lo sé" a que invente.
- **IDs deterministas en la ingesta** (archivo + posición): volver a indexar sobrescribe en vez de duplicar.
- **Fragmentación por párrafos con solapamiento:** evita cortar ideas a la mitad y conserva contexto en los bordes.
- **OpenRouter:** una sola clave para el LLM y los embeddings; cambiar de modelo es editar el `.env`.
- **El bot no accede a datos:** solo habla con la API por HTTP, así que la lógica se puede probar y reutilizar sin Telegram.
