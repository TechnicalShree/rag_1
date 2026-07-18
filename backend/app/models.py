from pydantic import BaseModel


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    suggestions: list[str]
    topics: list[str]


class QueryRequest(BaseModel):
    document_id: str
    question: str
    top_k: int = 4


class SourceChunk(BaseModel):
    text: str
    page: int
    score: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]


class DocRequest(BaseModel):
    document_id: str


class EvaluateRequest(BaseModel):
    document_id: str
    question: str
    answer: str
    contexts: list[str]


class EvaluateResponse(BaseModel):
    metrics: dict[str, float | None]
