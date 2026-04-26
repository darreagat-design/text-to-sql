# Text-to-SQL Visual + Agente Legal RAG

## Objetivo del proyecto

Este repositorio contiene dos agentes separados:

- Un agente legal RAG que consulta leyes de Guatemala usando PDFs + embeddings + PGVector.
- Un agente Text-to-SQL visual que recibe una pregunta en lenguaje natural, genera SQL, ejecuta la consulta, responde en texto y muestra una tabla y una gráfica cuando aplica.

La tarea principal nueva de este proyecto es el flujo **Text-to-SQL visual** con:

- backend en FastAPI
- frontend en React
- soporte para SQLite
- opción preparada para PostgreSQL
- respuesta estructurada en JSON

## Estructura del proyecto

```text
.
|-- agent.py                  # Agente legal RAG principal
|-- chain.py                  # Variante del flujo legal con prompt dinámico
|-- ingestor.py               # Ingesta PDFs legales a PGVector
|-- query.py                  # Prueba simple de búsqueda vectorial legal
|-- text_to_sql_core.py       # Lógica compartida de Text-to-SQL
|-- backend/
|   |-- __init__.py
|   `-- main.py               # API FastAPI
|-- frontend/
|   |-- package.json
|   |-- vite.config.js
|   `-- src/
|       |-- App.jsx           # UI principal
|       |-- main.jsx
|       `-- styles.css
|-- text-to-sql/
|   |-- agent.py              # Agente CLI/LangGraph Text-to-SQL original
|   `-- Chinook.db            # Base SQLite por defecto
|-- docs/
|   |-- codigo-civil.pdf
|   `-- codigo-de-trabajo.pdf
|-- langgraph.json
|-- pyproject.toml
`-- compose.yml
```

## Requisitos

- Python 3.12+
- `uv`
- Node.js 18+
- `OPENAI_API_KEY` en `.env`

Ejemplo de `.env`:

```bash
OPENAI_API_KEY=sk-tu-clave
```

## Cómo levantar el proyecto para pruebas UI

### 1. Instalar dependencias Python

Desde la raíz del proyecto `week-11`:

```powershell
uv sync
```

### 2. Levantar backend

También desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

Prueba rápida:

```text
http://127.0.0.1:8000/api/health
```

### 3. Levantar frontend

En otra terminal:

```powershell
cd frontend
npm install
```

Luego inicia Vite con este comando:

```powershell
node .\node_modules\vite\bin\vite.js
```

Nota importante para Windows:
Si la ruta del proyecto contiene `&`, `npm run dev` puede fallar por cómo resuelve el script `.bin\vite`. Por eso el comando directo con `node .\node_modules\vite\bin\vite.js` es el más confiable en este proyecto.

Frontend:

```text
http://127.0.0.1:5173
```

## Flujo de prueba recomendado

1. Abre `http://127.0.0.1:5173`
2. Deja `SQLite (Chinook)` seleccionado
3. Escribe una pregunta como:

```text
Which 5 artists have the most albums?
```

4. Presiona `Ejecutar`

Deberías ver:

- respuesta textual
- SQL generado
- tabla con resultados
- gráfica si el resultado se puede graficar

## Conexiones soportadas

### SQLite

- Es la opción por defecto.
- Usa `text-to-sql/Chinook.db`.

### PostgreSQL

- Está preparada en backend y frontend.
- Debes seleccionar `PostgreSQL` e ingresar un connection string completo.

Ejemplo:

```text
postgresql+psycopg://postgres:postgres@localhost:5432/mibasedatos
```

## API del backend

Endpoint principal:

```text
POST /api/query
```

Payload:

```json
{
  "connection_type": "sqlite",
  "connection_string": null,
  "question": "Which 5 artists have the most albums?"
}
```

Respuesta:

```json
{
  "answer": "Los 5 artistas con más álbumes son ...",
  "sql": "SELECT ...",
  "table": {
    "columns": ["Artist", "Albums"],
    "rows": [
      {
        "Artist": "Iron Maiden",
        "Albums": 21
      }
    ],
    "row_count": 1
  },
  "chart": {
    "enabled": true,
    "type": "bar",
    "x_key": "Artist",
    "y_keys": ["Albums"],
    "data": [
      {
        "Artist": "Iron Maiden",
        "Albums": 21
      }
    ],
    "reason": null
  },
  "error": null
}
```

## Ejemplos de preguntas

- `Which 5 artists have the most albums?`
- `What are the top 10 tracks by duration?`
- `How many invoices were created per country?`
- `Show total sales by employee.`
- `Which customers spent the most money?`

## Manejo de errores

El backend devuelve un JSON controlado para estos casos:

- pregunta vacía
- error de conexión
- PostgreSQL sin connection string
- pregunta no respondible con el esquema
- SQL inválido o no seguro
- error al ejecutar la consulta
- resultado no graficable

Si no aplica gráfica, `chart.enabled` será `false` y se devolverá una razón en `chart.reason`.

## Agente legal RAG

El agente legal no fue eliminado. Sigue separado del flujo Text-to-SQL.

Archivos principales:

- `agent.py`
- `chain.py`
- `ingestor.py`
- `query.py`

Si quieres usarlo, recuerda que depende de PostgreSQL + PGVector y de la ingesta del PDF legal.
