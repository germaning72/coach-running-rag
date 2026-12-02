# Guía de documentos

La calidad de las respuestas depende sobre todo de cómo están escritos los documentos de `data/docs/`. Esta guía explica qué formato usar, cómo redactarlos y cómo actualizar la base de conocimiento.

## Cómo se procesa un documento

1. Se lee el archivo completo (`app/chunking.py`).
2. Se divide en **párrafos**, separados por una línea en blanco.
3. Los párrafos se agrupan en fragmentos de hasta 1500 caracteres. Cada fragmento repite los últimos 200 caracteres del anterior.
4. Un párrafo de más de 1500 caracteres se corta a la fuerza cada 1300 caracteres, a veces en medio de una palabra.
5. Cada fragmento se convierte en un vector y se guarda con el nombre del archivo.

Al responder, el modelo ve solo los fragmentos más parecidos a la pregunta, **no el documento completo**.

## Formato recomendado: Markdown (`.md`) en UTF-8

| Formato | Valoración | Motivo |
|---|---|---|
| Markdown (`.md`) | Óptimo | Se lee sin pérdidas. Títulos, listas y negritas quedan dentro del fragmento y ayudan al modelo a entender el contexto. Se versiona bien en git |
| Texto plano (`.txt`) | Bueno | Se lee sin pérdidas, pero sin estructura visible |
| PDF digital | Aceptable | Se extrae página por página: se pierden títulos y párrafos, se mezclan encabezados y números de página, las columnas pueden desordenarse y las tablas se rompen. Conviene convertirlo a Markdown antes |
| PDF escaneado | No sirve | Es una imagen y no hay OCR: no aporta texto |
| `.docx`, `.html`, `.csv`, `.xlsx`, imágenes | Se ignoran | Hay que convertirlos a `.md` primero |

## Reglas de redacción

| Regla | Por qué |
|---|---|
| **Un tema por archivo**, con nombre descriptivo en minúsculas y guiones bajos: `hidratacion_en_carrera.md` | El nombre del archivo es la fuente que se cita al usuario |
| **Secciones autosuficientes:** cada sección `##` debe entenderse sin leer las anteriores. Repetir el sujeto (*"En el plan 5K, la semana 3…"*) en lugar de *"En esta semana…"* | El fragmento llega solo al modelo, sin el título de su sección |
| **Párrafos cortos** (menos de 1500 caracteres) separados por una línea en blanco | Evita cortes forzados en mitad de una idea |
| **Usar las palabras con que pregunta la gente:** *"dolor en la tibia (periostitis tibial)"* | La búsqueda compara significados; el vocabulario del usuario mejora la coincidencia |
| **Cifras con unidad y rango:** *"cada 500 a 800 km"*, *"3 series de 12"* | Respuestas concretas y verificables |
| **Preguntas frecuentes como títulos:** `## ¿Cada cuánto cambio las zapatillas?` | Una pregunta escrita igual que la del usuario es el fragmento que mejor coincide |
| **Listas en vez de tablas grandes** | Una tabla larga queda en un solo bloque y, si se corta, pierde su encabezado |
| **Sin metadatos YAML** (`---` al inicio) | No se interpretan y se indexarían como texto |
| **Una línea de aviso** en temas de salud | Refuerza la regla del bot de derivar a un profesional |

## Plantilla

> El contenido de esta plantilla es de ejemplo para mostrar la estructura; revisa las cifras antes de usarla como documento real.

```markdown
# Hidratación en carrera

Documento orientativo. No reemplaza la evaluación de un profesional de la salud.

## ¿Cuánta agua tomo antes de correr?

Antes de una carrera de menos de 60 minutos, basta con tomar entre 300 y 500 ml
de agua en las 2 horas previas. No hace falta beber justo antes de salir.

## ¿Necesito bebidas isotónicas al correr?

En carreras de menos de 60 minutos, el agua es suficiente para la mayoría de
corredores recreativos. Las bebidas con sales y carbohidratos se recomiendan en
salidas de más de 60 a 90 minutos o con mucho calor.

## Señales de deshidratación al correr

- Sed intensa, boca seca o mareo.
- Orina oscura después del entrenamiento.
- Si aparece confusión o desorientación, detente y pide ayuda.
```

## Cómo actualizar la base de conocimiento

El bot responde con la copia indexada en `qdrant_data/`, no con los archivos de `data/docs/`. Después de cualquier cambio hay que reindexar:

1. Detener la API (en modo local solo un proceso puede abrir `qdrant_data/`).
2. Agregar, editar o borrar archivos en `data/docs/`.
3. Agregar a `eval/preguntas.json` 2 o 3 preguntas que el documento nuevo debe responder.
4. Reindexar: `python -m app.ingest --reset`. El `--reset` evita que queden fragmentos viejos de archivos borrados o acortados.
5. Evaluar: `python -m eval.run_eval`. El hit rate debería mantenerse cerca del 90 % o más.
6. Volver a iniciar la API y el bot.

## Lista de verificación

- [ ] Archivo `.md` o `.txt` en UTF-8, dentro de `data/docs/`.
- [ ] Nombre descriptivo, sin espacios ni tildes.
- [ ] Cada sección se entiende sola y ningún párrafo supera unas 15 líneas.
- [ ] Preguntas de evaluación agregadas en `eval/preguntas.json`.
- [ ] Reindexado con `--reset` y evaluación revisada.
