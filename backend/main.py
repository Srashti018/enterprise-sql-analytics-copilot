import os
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from backend.database import get_database_schema, ingest_csv_to_table, init_sample_db
from backend.sql_agent import run_nl2sql_query

app = FastAPI(title="Enterprise NL2SQL & Engagement Analytics Copilot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_sample_db()


class QueryRequest(BaseModel):
    question: str


@app.get("/")
def serve_frontend():
    index_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html")
    return FileResponse(index_path)


@app.get("/schema")
def read_schema():
    return {"tables": get_database_schema()}


@app.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")
    content = await file.read()
    try:
        result = ingest_csv_to_table(content, file.filename)
        return {"status": "indexed", **result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/query")
def query_database(payload: QueryRequest):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        return run_nl2sql_query(payload.question)
    except ValueError as guard_err:
        raise HTTPException(status_code=400, detail=str(guard_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))