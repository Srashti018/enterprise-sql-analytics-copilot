import os
import re
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from backend.database import get_connection, get_database_schema

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

FORBIDDEN_SQL_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|REPLACE|CREATE|ATTACH|DETACH|PRAGMA|EXEC)\b",
    re.IGNORECASE,
)


class SQLGenerationPlan(BaseModel):
    sql_query: str = Field(description="A valid, read-only SQLite SELECT query answering the user's question.")
    reasoning: str = Field(description="Brief explanation of how tables and joins were chosen.")


def validate_read_only_sql(sql: str) -> str:
    """Enforces strict SELECT-only execution to prevent destructive or mutating queries."""
    cleaned = sql.strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")):
        raise ValueError("Security Guardrail Blocked: Only read-only SELECT queries are permitted.")
    if ";" in cleaned:
        raise ValueError("Security Guardrail Blocked: Multiple stacked SQL statements are not allowed.")
    match = FORBIDDEN_SQL_KEYWORDS.search(cleaned)
    if match:
        raise ValueError(f"Security Guardrail Blocked: Disallowed SQL keyword '{match.group(0).upper()}'.")
    return cleaned


def run_nl2sql_query(question: str) -> dict:
    start_time = time.perf_counter()
    schema = get_database_schema()

    schema_prompt = "\n".join(
        f"Table `{tbl}` ({info['row_count']} rows): "
        + ", ".join(f"{c['name']} ({c['type']})" for c in info["columns"])
        for tbl, info in schema.items()
    )

    system_instruction = (
        "You are an Enterprise SQL & Analytics Architect. Convert the user's business question into a single "
        "accurate, read-only SQLite SELECT query using ONLY the tables and columns defined in the schema below.\n"
        "- Never invent table or column names.\n"
        "- Use clear column aliases (e.g., AS total_revenue) and ROUND(..., 2) for currency/percentages.\n"
        "- Limit large unaggregated result sets to 50 rows.\n\n"
        f"DATABASE SCHEMA:\n{schema_prompt}"
    )

    plan_response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=SQLGenerationPlan,
            temperature=0.1,
        ),
    )

    plan = SQLGenerationPlan.model_validate_json(plan_response.text)
    safe_sql = validate_read_only_sql(plan.sql_query)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(safe_sql)
        rows = [dict(row) for row in cursor.fetchall()]
        columns = list(rows[0].keys()) if rows else [desc[0] for desc in (cursor.description or [])]
    finally:
        conn.close()

    summary_prompt = (
        f"User Question: {question}\n"
        f"Executed SQL: {safe_sql}\n"
        f"Query Results ({len(rows)} rows): {rows[:25]}\n\n"
        "Write a concise, executive-ready insight summarizing the query results in 2–4 bullet points or sentences. "
        "Include exact figures from the results. Do not mention SQL internals unless helpful."
    )

    summary_response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=summary_prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )

    latency_ms = round((time.perf_counter() - start_time) * 1000)

    return {
        "answer": summary_response.text.strip(),
        "sql_query": safe_sql,
        "reasoning": plan.reasoning,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "latency_ms": latency_ms,
    }