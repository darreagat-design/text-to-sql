from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from text_to_sql_core import run_structured_query


class QueryRequest(BaseModel):
    connection_type: str = Field(default="sqlite", pattern="^(sqlite|postgresql)$")
    connection_string: str | None = None
    question: str


class TablePayload(BaseModel):
    columns: list[str]
    rows: list[dict]
    row_count: int


class ChartPayload(BaseModel):
    enabled: bool
    type: str | None = None
    x_key: str | None = None
    y_keys: list[str] = Field(default_factory=list)
    data: list[dict] = Field(default_factory=list)
    reason: str | None = None


class QueryResponse(BaseModel):
    answer: str
    sql: str | None = None
    table: TablePayload | None = None
    chart: ChartPayload
    error: str | None = None


app = FastAPI(title="Text-to-SQL Visual API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def healthcheck():
    return {"status": "ok"}


@app.post("/api/query", response_model=QueryResponse)
def query(payload: QueryRequest):
    return run_structured_query(
        question=payload.question,
        connection_type=payload.connection_type,
        connection_string=payload.connection_string,
    )
