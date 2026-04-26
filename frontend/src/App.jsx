import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
const COLORS = ["#2364aa", "#3da35d", "#f4a259", "#bc4b51", "#6a4c93"];

function ChartPanel({ chart }) {
  if (!chart) {
    return null;
  }

  if (!chart.enabled) {
    return <p className="muted">{chart.reason ?? "No aplica grafica."}</p>;
  }

  if (chart.type === "line") {
    return (
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={chart.data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey={chart.x_key} />
          <YAxis />
          <Tooltip />
          <Legend />
          {chart.y_keys.map((key, index) => (
            <Line
              key={key}
              type="monotone"
              dataKey={key}
              stroke={COLORS[index % COLORS.length]}
              strokeWidth={2}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    );
  }

  if (chart.type === "pie") {
    const pieKey = chart.y_keys[0];
    return (
      <ResponsiveContainer width="100%" height={320}>
        <PieChart>
          <Tooltip />
          <Legend />
          <Pie
            data={chart.data}
            dataKey={pieKey}
            nameKey={chart.x_key}
            outerRadius={110}
            label
          >
            {chart.data.map((entry, index) => (
              <Cell
                key={`${entry[chart.x_key]}-${index}`}
                fill={COLORS[index % COLORS.length]}
              />
            ))}
          </Pie>
        </PieChart>
      </ResponsiveContainer>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={320}>
      <BarChart data={chart.data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey={chart.x_key} />
        <YAxis />
        <Tooltip />
        <Legend />
        {chart.y_keys.map((key, index) => (
          <Bar
            key={key}
            dataKey={key}
            fill={COLORS[index % COLORS.length]}
            radius={[8, 8, 0, 0]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

function ResultsTable({ table }) {
  if (!table) {
    return null;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {table.columns.map((column) => (
              <th key={column}>{column}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((row, index) => (
            <tr key={index}>
              {table.columns.map((column) => (
                <td key={`${index}-${column}`}>{String(row[column] ?? "")}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function App() {
  const [connectionType, setConnectionType] = useState("sqlite");
  const [connectionString, setConnectionString] = useState("");
  const [question, setQuestion] = useState(
    "Which 5 artists have the most albums?"
  );
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setResult(null);

    try {
      const response = await fetch(`${API_URL}/api/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          connection_type: connectionType,
          connection_string:
            connectionType === "postgresql" ? connectionString : null,
          question,
        }),
      });

      const payload = await response.json();
      setResult(payload);
    } catch (error) {
      setResult({
        answer: "",
        sql: null,
        table: null,
        chart: {
          enabled: false,
          type: null,
          x_key: null,
          y_keys: [],
          data: [],
          reason: "No se pudo renderizar la grafica.",
        },
        error: error.message,
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page">
      <section className="hero">
        <p className="eyebrow">LangChain + FastAPI + React</p>
        <h1>Text-to-SQL Visual</h1>
        <p className="lead">
          Pregunta en lenguaje natural, inspecciona el SQL generado y visualiza
          resultados desde SQLite o PostgreSQL.
        </p>
      </section>

      <section className="panel">
        <form className="form" onSubmit={handleSubmit}>
          <label>
            Conexion
            <select
              value={connectionType}
              onChange={(event) => setConnectionType(event.target.value)}
            >
              <option value="sqlite">SQLite (Chinook)</option>
              <option value="postgresql">PostgreSQL</option>
            </select>
          </label>

          {connectionType === "postgresql" ? (
            <label>
              Connection string
              <input
                type="text"
                placeholder="postgresql+psycopg://user:pass@localhost:5432/dbname"
                value={connectionString}
                onChange={(event) => setConnectionString(event.target.value)}
              />
            </label>
          ) : null}

          <label>
            Pregunta
            <textarea
              rows="4"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
            />
          </label>

          <button type="submit" disabled={loading}>
            {loading ? "Consultando..." : "Ejecutar"}
          </button>
        </form>
      </section>

      {result ? (
        <section className="results">
          <article className="panel">
            <h2>Respuesta</h2>
            {result.error ? (
              <p className="error">{result.error}</p>
            ) : (
              <p>{result.answer || "Sin respuesta textual."}</p>
            )}
          </article>

          <article className="panel">
            <h2>SQL generado</h2>
            <pre>{result.sql ?? "No se genero SQL."}</pre>
          </article>

          <article className="panel">
            <h2>Tabla</h2>
            {result.table ? (
              <ResultsTable table={result.table} />
            ) : (
              <p className="muted">No hay tabla para mostrar.</p>
            )}
          </article>

          <article className="panel">
            <h2>Grafica</h2>
            <ChartPanel chart={result.chart} />
          </article>
        </section>
      ) : null}
    </main>
  );
}
