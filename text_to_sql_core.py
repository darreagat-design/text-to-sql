import json
from numbers import Number
import pathlib
import re
import shutil
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

ROOT_DIR = pathlib.Path(__file__).resolve().parent
TEXT_TO_SQL_DIR = ROOT_DIR / "text-to-sql"
DEFAULT_SQLITE_PATH = TEXT_TO_SQL_DIR / "Chinook.db"
FALLBACK_SQLITE_PATH = ROOT_DIR / "Chinook.db"

load_dotenv(ROOT_DIR / ".env")
load_dotenv()

MODEL = init_chat_model("gpt-5.2")


def _sqlite_uri(path: pathlib.Path) -> str:
    return f"sqlite:///{path.resolve().as_posix()}"


def ensure_sqlite_database() -> pathlib.Path:
    if DEFAULT_SQLITE_PATH.exists():
        return DEFAULT_SQLITE_PATH

    if FALLBACK_SQLITE_PATH.exists():
        DEFAULT_SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FALLBACK_SQLITE_PATH, DEFAULT_SQLITE_PATH)
        return DEFAULT_SQLITE_PATH

    raise FileNotFoundError(
        "No se encontro Chinook.db en text-to-sql/ ni en la raiz del proyecto."
    )


def resolve_connection_uri(
    connection_type: str = "sqlite",
    connection_string: str | None = None,
) -> str:
    if connection_type == "sqlite":
        return _sqlite_uri(ensure_sqlite_database())

    if connection_type == "postgresql":
        if not connection_string:
            raise ValueError(
                "Debes proporcionar un connection string de PostgreSQL."
            )
        return connection_string

    raise ValueError("Tipo de conexion no soportado. Usa sqlite o postgresql.")


def build_system_prompt(db: SQLDatabase) -> str:
    return """
You are an agent designed to interact with a SQL database.
Given an input question, create a syntactically correct {dialect} query to run,
then look at the results of the query and return the answer. Unless the user
specifies a specific number of examples they wish to obtain, always limit your
query to at most {top_k} results.

You can order the results by a relevant column to return the most interesting
examples in the database. Never query for all the columns from a specific table,
only ask for the relevant columns given the question.

You MUST double check your query before executing it. If you get an error while
executing a query, rewrite the query and try again.

DO NOT make any DML statements (INSERT, UPDATE, DELETE, DROP etc.) to the
database.

To start you should ALWAYS look at the tables in the database to see what you
can query. Do NOT skip this step.

Then you should query the schema of the most relevant tables.

The currency in our database is the Guatemalan Quetzal (GTQ).
""".format(dialect=db.dialect, top_k=5)


def create_sql_agent(connection_uri: str | None = None):
    db = SQLDatabase.from_uri(connection_uri or resolve_connection_uri("sqlite"))
    toolkit = SQLDatabaseToolkit(db=db, llm=MODEL)
    return create_agent(
        MODEL,
        toolkit.get_tools(),
        system_prompt=build_system_prompt(db),
    )


def _render_content(content: Any) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
        return "\n".join(part for part in parts if part)

    return str(content)


def _extract_json_block(raw_text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        raise ValueError("El modelo no devolvio un JSON valido.")
    return json.loads(match.group(0))


def _is_safe_query(sql: str) -> bool:
    normalized = sql.strip().lower()
    if not normalized:
        return False
    if not (normalized.startswith("select") or normalized.startswith("with")):
        return False

    banned_terms = [
        "insert ",
        "update ",
        "delete ",
        "drop ",
        "alter ",
        "truncate ",
        "create ",
        "grant ",
        "revoke ",
    ]
    return not any(term in normalized for term in banned_terms)


def _serialize_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, Number):
        return float(value) if not isinstance(value, int) else value
    return str(value)


def _execute_sql(db: SQLDatabase, sql: str) -> dict[str, Any]:
    with db._engine.connect() as connection:
        result = connection.execute(text(sql))
        rows = result.fetchall()
        columns = list(result.keys())

    serialized_rows = [
        {column: _serialize_value(value) for column, value in zip(columns, row)}
        for row in rows
    ]

    return {
        "columns": columns,
        "rows": serialized_rows,
        "row_count": len(serialized_rows),
    }


def _looks_numeric(values: list[Any]) -> bool:
    sample = [value for value in values if value is not None][:5]
    return bool(sample) and all(isinstance(value, Number) for value in sample)


def infer_chart(table: dict[str, Any] | None, question: str) -> dict[str, Any]:
    if not table or not table.get("rows"):
        return {
            "enabled": False,
            "type": None,
            "x_key": None,
            "y_keys": [],
            "data": [],
            "reason": "No hay datos para graficar.",
        }

    columns = table["columns"]
    rows = table["rows"]

    if len(columns) < 2:
        return {
            "enabled": False,
            "type": None,
            "x_key": None,
            "y_keys": [],
            "data": [],
            "reason": "La consulta no devolvio suficientes columnas para una grafica.",
        }

    numeric_columns = []
    label_columns = []
    for column in columns:
        values = [row.get(column) for row in rows]
        if _looks_numeric(values):
            numeric_columns.append(column)
        else:
            label_columns.append(column)

    if not numeric_columns:
        return {
            "enabled": False,
            "type": None,
            "x_key": None,
            "y_keys": [],
            "data": [],
            "reason": "No se encontro ninguna columna numerica para graficar.",
        }

    x_key = label_columns[0] if label_columns else columns[0]
    y_keys = [column for column in numeric_columns if column != x_key] or numeric_columns

    if not y_keys:
        return {
            "enabled": False,
            "type": None,
            "x_key": None,
            "y_keys": [],
            "data": [],
            "reason": "No se pudo identificar una combinacion util de ejes.",
        }

    lowered_question = question.lower()
    line_hints = ("trend", "tendencia", "over time", "year", "month", "date", "fecha")
    pie_hints = ("distribution", "share", "porcentaje", "proporcion", "participacion")

    chart_type = "bar"
    if any(hint in lowered_question for hint in line_hints) or any(
        token in x_key.lower() for token in ("date", "year", "month", "fecha", "anio")
    ):
        chart_type = "line"
    elif len(y_keys) == 1 and len(rows) <= 8 and any(
        hint in lowered_question for hint in pie_hints
    ):
        chart_type = "pie"

    return {
        "enabled": True,
        "type": chart_type,
        "x_key": x_key,
        "y_keys": y_keys,
        "data": rows,
        "reason": None,
    }


def _build_schema_context(db: SQLDatabase) -> str:
    table_names = list(db.get_usable_table_names())
    if not table_names:
        raise ValueError("La base de datos no contiene tablas utilizables.")
    return db.get_table_info(table_names)


def _generate_sql(question: str, db: SQLDatabase) -> str:
    schema_context = _build_schema_context(db)
    prompt = f"""
You generate exactly one safe SQL query for a {db.dialect} database.
Return ONLY valid JSON with the keys:
- sql: string or null
- error: string or null

Rules:
- Only generate read-only SQL.
- Prefer SELECT statements and allow WITH clauses.
- Never use INSERT, UPDATE, DELETE, DROP, ALTER, CREATE or TRUNCATE.
- Unless the user asks for a different amount, limit detailed result sets to 20 rows.
- If the question cannot be answered from the schema, set sql to null and explain the reason in error.

Question:
{question}

Schema:
{schema_context}
"""

    response = MODEL.invoke(prompt)
    payload = _extract_json_block(_render_content(response.content))
    sql = payload.get("sql")
    error = payload.get("error")

    if error and not sql:
        raise ValueError(error)
    if not isinstance(sql, str) or not _is_safe_query(sql):
        raise ValueError("No se pudo generar una consulta SELECT segura.")

    return sql.strip()


def _generate_answer(question: str, sql: str, table: dict[str, Any]) -> str:
    if table["row_count"] == 0:
        return "La consulta se ejecuto correctamente, pero no devolvio resultados."

    prompt = f"""
You are answering a database question in Spanish.
Return ONLY valid JSON with the key:
- answer: string

Question:
{question}

SQL:
{sql}

Rows:
{json.dumps(table["rows"], ensure_ascii=False)}
"""

    response = MODEL.invoke(prompt)
    payload = _extract_json_block(_render_content(response.content))
    answer = payload.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("No se pudo generar una respuesta legible.")
    return answer.strip()


def run_structured_query(
    question: str,
    connection_type: str = "sqlite",
    connection_string: str | None = None,
) -> dict[str, Any]:
    result = {
        "answer": "",
        "sql": None,
        "table": None,
        "chart": {
            "enabled": False,
            "type": None,
            "x_key": None,
            "y_keys": [],
            "data": [],
            "reason": "La consulta aun no se ha ejecutado.",
        },
        "error": None,
    }

    if not question.strip():
        result["error"] = "La pregunta no puede estar vacia."
        return result

    try:
        connection_uri = resolve_connection_uri(connection_type, connection_string)
        db = SQLDatabase.from_uri(connection_uri)
    except (FileNotFoundError, ValueError) as exc:
        result["error"] = str(exc)
        return result

    try:
        with db._engine.connect():
            pass
    except SQLAlchemyError as exc:
        result["error"] = f"Error de conexion: {exc}"
        return result

    try:
        sql = _generate_sql(question, db)
        table = _execute_sql(db, sql)
        answer = _generate_answer(question, sql, table)
        chart = infer_chart(table, question)

        result["answer"] = answer
        result["sql"] = sql
        result["table"] = table
        result["chart"] = chart
    except (ValueError, SQLAlchemyError) as exc:
        result["error"] = str(exc)

    return result
