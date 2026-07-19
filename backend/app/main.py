import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models import (
    ChatRequest,
    ChatResponse,
    DocRequest,
    EvaluateRequest,
    EvaluateResponse,
    QueryRequest,
    QueryResponse,
    UploadResponse,
)
from app.services import agent, document_processor, rag_pipeline

MAX_PDF_BYTES = 50 * 1024 * 1024

app = FastAPI(title="Single-Source Retrieval", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...), description: str = Form("")):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")
    data = await file.read()
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(400, "PDF exceeds 50 MB limit")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        document_id, chunks = document_processor.ingest_pdf(tmp_path, file.filename)
    except ValueError as e:
        raise HTTPException(400, str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    return UploadResponse(
        document_id=document_id,
        filename=file.filename,
        chunk_count=len(chunks),
        suggestions=rag_pipeline.suggest_questions(document_id),
        topics=rag_pipeline.extract_topics(document_id),
    )


@app.post("/api/query", response_model=QueryResponse)
def query(req: QueryRequest):
    try:
        return rag_pipeline.answer_question(req.document_id, req.question, req.top_k)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if req.memory_mode not in ("full", "window", "summary"):
        raise HTTPException(400, "memory_mode must be full, window, or summary")
    return agent.chat(req.session_id, req.message, req.document_id, req.memory_mode)


@app.delete("/api/chat/{session_id}")
def clear_chat(session_id: str):
    agent.clear_session(session_id)
    return {"status": "cleared"}


@app.post("/api/suggestions")
def suggestions(req: DocRequest):
    return {"suggestions": rag_pipeline.suggest_questions(req.document_id)}


@app.post("/api/topics")
def topics(req: DocRequest):
    return {"topics": rag_pipeline.extract_topics(req.document_id)}


@app.post("/api/evaluate", response_model=EvaluateResponse)
async def evaluate(req: EvaluateRequest):
    from app.services.evaluator import evaluate as ragas_eval  # heavy import, lazy

    return {"metrics": await ragas_eval(req.question, req.answer, req.contexts)}
