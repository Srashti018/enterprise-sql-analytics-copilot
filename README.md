# Enterprise NL2SQL & Engagement Analytics Copilot

A full-stack Natural-Language-to-SQL (NL2SQL) and KPI intelligence platform built with **FastAPI**, **Google Gemini (`gemini-3.5-flash-lite`)**, **SQLite / Pandas**, and a **3-pane executive analytics UI**.

Query relational employee performance, sales quota attainment, and recognition award databases in plain English—or upload custom `.csv` datasets to dynamically generate queryable SQL tables with verifiable read-only SQL execution and latency telemetry.

---

## Architecture & Pipeline

```text
CSV Upload ──▶ Pandas Schema Sanitizer ──▶ SQLite Relational Tables
                                                    │
User Query ──▶ Schema Grounding + Gemini 3.5 Flash-Lite (Structured JSON)
                                                    │
                                                    ▼
                                  Read-Only SELECT Guardrail Validator
                                                    │
                                                    ▼
                           SQLite Execution ──▶ Live Data Table + Executive Summary + SQL Audit
```

---

## Key Features

* **Schema-Grounded NL2SQL Engine:** Inspects live database tables, column types, and row counts to generate accurate SQLite `SELECT` queries via Pydantic-validated structured outputs.
* **Strict Read-Only Security Guardrails:** Validates every generated query before execution, blocking mutating or destructive statements (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `PRAGMA`, or stacked queries).
* **Instant CSV-to-SQL Ingestion:** Upload any `.csv` file from the left sidebar to sanitize column headers and create a queryable SQLite table on the fly.
* **SQL Audit & Telemetry Inspector:** Displays the exact generated SQL query, planner reasoning, row count, and end-to-end latency (`ms`) alongside formatted executive insights and sortable result tables.

---

## Tech Stack

* **Backend:** Python, FastAPI, Uvicorn, Pydantic
* **AI & Structured Outputs:** Google GenAI SDK (`gemini-3.5-flash-lite`)
* **Database & Data Processing:** SQLite3, Pandas
* **Frontend:** Vanilla HTML5, CSS3, JavaScript (Midnight Emerald & Slate 3-pane workspace)

---

## Local Setup & Quickstart

1. **Clone the repository**
   ```bash
   git clone [https://github.com/Srashti018/enterprise-sql-analytics-copilot.git](https://github.com/Srashti018/enterprise-sql-analytics-copilot.git)
   cd enterprise-sql-analytics-copilot
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your Gemini API key**
   Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_google_ai_studio_api_key_here
   ```

5. **Start the FastAPI server**
   ```bash
   uvicorn backend.main:app --reload
   ```
   Open **`http://127.0.0.1:8000/`** in your browser to explore the seeded Sales & Incentives database or upload custom CSVs.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the 3-pane executive analytics workspace |
| `GET` | `/schema` | Returns live SQLite table names, row counts, and column metadata |
| `POST` | `/upload-csv` | Converts an uploaded `.csv` file into a queryable SQLite table |
| `POST` | `/query` | Translates a natural-language question into guarded read-only SQL and returns rows + summary |
