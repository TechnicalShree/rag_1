"""Retrieve -> rerank -> grounded generation via OpenRouter."""
import json

from openai import OpenAI

from app.config import settings
from app.services import document_processor, reranker

RETRIEVE_K = 10

SYSTEM_PROMPT = (
    "You are a document Q&A assistant. Answer the user's question using ONLY the "
    "provided context excerpts from the document. If the answer is not in the "
    "context, say you couldn't find it in the document. Be concise and cite page "
    "numbers like (p. 3) where relevant."
)


def _client() -> OpenAI:
    return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)


def _llm(messages: list[dict], **kwargs) -> str:
    resp = _client().chat.completions.create(
        model=settings.OPENROUTER_MODEL, messages=messages, **kwargs
    )
    return resp.choices[0].message.content or ""


def answer_question(document_id: str, question: str, top_k: int) -> dict:
    candidates = document_processor.search(document_id, question, RETRIEVE_K)
    top = reranker.rerank(question, candidates, top_k)
    context = "\n\n".join(f"[Page {c['page']}] {c['text']}" for c in top)
    answer = _llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        temperature=0.2,
    )
    return {"answer": answer, "sources": top}


def _sample_text(document_id: str, max_chars: int = 6000) -> str:
    _, chunks = document_processor.load_document(document_id)
    text = ""
    for c in chunks:
        text += c["text"] + "\n"
        if len(text) >= max_chars:
            break
    return text


def _json_list(prompt: str) -> list[str]:
    raw = _llm(
        [{"role": "user", "content": prompt + '\nRespond with ONLY a JSON array of strings.'}],
        temperature=0.5,
    )
    try:
        raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        out = json.loads(raw)
        return [str(x) for x in out][:8]
    except (json.JSONDecodeError, TypeError):
        return []


def suggest_questions(document_id: str) -> list[str]:
    return _json_list(
        "Suggest 4 short, interesting questions a reader might ask about this document "
        f"excerpt:\n\n{_sample_text(document_id)}"
    )


def extract_topics(document_id: str) -> list[str]:
    return _json_list(
        f"List 5-8 main topics (2-4 words each) covered in this document excerpt:\n\n{_sample_text(document_id)}"
    )
