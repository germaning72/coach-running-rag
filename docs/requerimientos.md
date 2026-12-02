# Requerimientos

## Requerimientos funcionales

| ID | Requerimiento | Implementación | Estado |
|---|---|---|---|
| RF-01 | Mostrar instrucciones de uso con `/start` o `/ayuda`, junto con un aviso de que es un asistente informativo | `app/telegram_bot.py` | Cumple |
| RF-02 | Registrar o actualizar el perfil: nivel (principiante, intermedio, avanzado), días por semana (1 a 7) y objetivo | `telegram_bot.py`, `profiles.py`, `PUT /profile` | Cumple |
| RF-03 | Responder preguntas libres con información recuperada de los documentos | `retriever.py`, `llm.py`, `POST /ask` | Cumple |
| RF-04 | Citar los documentos usados en cada respuesta | `llm.py` (prompt de sistema) | Cumple |
| RF-05 | Admitir que no sabe cuando no hay contexto relevante, en lugar de inventar | `retriever.py` (`MIN_SCORE`), `llm.py` | Cumple |
| RF-06 | Derivar a un profesional de la salud ante dolor o lesión | `llm.py` | Cumple |
| RF-07 | Cargar documentos PDF, Markdown y TXT | `chunking.py`, `ingest.py` | Cumple |
| RF-08 | Medir la calidad de la búsqueda (hit rate y MRR) | `eval/run_eval.py` | Cumple |
| RF-09 | Recordar la conversación (preguntas de seguimiento) | — | Pendiente |

## Requerimientos técnicos

| Requisito | Detalle |
|---|---|
| Python | 3.11 o superior |
| Dependencias | Ver `requirements.txt`: FastAPI, Uvicorn, qdrant-client, openai, anthropic, python-telegram-bot, httpx, pypdf, python-dotenv, pytest |
| Clave de IA | `OPENROUTER_API_KEY` con saldo. Cada pregunta consume 1 embedding y 1 respuesta del modelo; la ingesta consume 1 embedding por fragmento |
| Bot de Telegram | `TELEGRAM_BOT_TOKEN`, creado con @BotFather |
| Red | Salida a `openrouter.ai` y `api.telegram.org`. No necesita puertos abiertos hacia internet: el bot consulta a Telegram (polling) |
| Procesos | Dos procesos encendidos a la vez: la API (puerto 8000) y el bot |
| Docker | Opcional, solo para ejecutar Qdrant como servidor aparte |

## Requerimientos no funcionales

- **Veracidad:** las respuestas se limitan al contenido de los documentos y citan su fuente.
- **Seguridad de la información:** las claves viven solo en `.env`, que está excluido del repositorio. La API escucha en `localhost` por defecto.
- **Facilidad de prueba:** las pruebas automáticas no necesitan claves ni servicios externos.
- **Portabilidad:** corre sin Docker en Windows, Linux y macOS; con Docker, en cualquier servidor.

## Riesgos y hoja de ruta

| Prioridad | Punto | Acción recomendada |
|---|---|---|
| Alta | La API no tiene autenticación; en un servidor público cualquiera podría usarla y gastar saldo de la clave de IA | Clave compartida entre bot y API, o no exponer la API públicamente |
| Alta | El bot debe estar encendido para responder | Desplegar en un servidor con disco persistente para `qdrant_data/` y `profiles.db` |
| Media | Sin límite de uso por usuario | Límite de preguntas por usuario por hora |
| Media | Los fragmentos no llevan el título de su sección | Fragmentación por títulos: anteponer `Documento › Sección` a cada fragmento |
| Media | Sin memoria de conversación | Guardar los últimos mensajes por usuario e incluirlos en el prompt |
| Media | Los documentos editados no se reindexan solos | Reindexar al arrancar si cambió algún archivo (comparando hashes) |
| Baja | En `/perfil`, una respuesta de error que no sea JSON deja al usuario sin mensaje | Capturar el error y responder con un mensaje claro |
| Baja | Los PDF pierden estructura y los escaneados no aportan texto | Convertir a Markdown antes de cargar, o agregar OCR |

### Ideas a futuro

- Integración con WhatsApp (API de WhatsApp Business de Meta).
- Búsqueda híbrida (vectores + BM25) y reranking.
- Herramientas externas que el LLM pueda llamar: clima, rutas para correr, eventos.
- Registro de entrenamientos y métricas del usuario.
- Más deportes con colecciones separadas.
