"""PDF -> page-aware overlapping chunks -> FAISS index persisted per document_id."""
import json
import uuid
from pathlib import Path

import faiss
import numpy as np
from pypdf import PdfReader

from app.config import settings
from app.services.embeddings import embed_texts

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def _chunk_pages(pages: list[tuple[int, str]]) -> list[dict]:
    chunks = []
    for page_no, text in pages:
        text = " ".join(text.split())
        start = 0
        while start < len(text):
            piece = text[start : start + CHUNK_SIZE]
            if piece.strip():
                chunks.append({"text": piece, "page": page_no})
            start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def _doc_dir(document_id: str) -> Path:
    return Path(settings.FAISS_INDEX_PATH) / document_id


def ingest_pdf(pdf_path: str, filename: str) -> tuple[str, list[dict]]:
    reader = PdfReader(pdf_path)
    pages = [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
    chunks = _chunk_pages(pages)
    if not chunks:
        raise ValueError("No extractable text found in PDF")

    vectors = embed_texts([c["text"] for c in chunks])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    document_id = uuid.uuid4().hex[:12]
    d = _doc_dir(document_id)
    d.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(d / "index.faiss"))
    (d / "chunks.json").write_text(json.dumps({"filename": filename, "chunks": chunks}))
    return document_id, chunks


def load_document(document_id: str) -> tuple[faiss.Index, list[dict]]:
    d = _doc_dir(document_id)
    if not (d / "index.faiss").exists():
        raise FileNotFoundError(f"Unknown document_id: {document_id}")
    index = faiss.read_index(str(d / "index.faiss"))
    chunks = json.loads((d / "chunks.json").read_text())["chunks"]
    return index, chunks


def search(document_id: str, query: str, k: int) -> list[dict]:
    index, chunks = load_document(document_id)
    qv = embed_texts([query])
    scores, ids = index.search(qv, min(k, len(chunks)))
    return [
        {**chunks[i], "score": float(s)}
        for s, i in zip(scores[0], ids[0])
        if i != -1
    ]
