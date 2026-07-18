"""RAGAS evaluation (LLM-judged via OpenRouter) + JSONL logging."""
import json
from datetime import datetime, timezone
from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from ragas import SingleTurnSample
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import Faithfulness, LLMContextPrecisionWithoutReference, ResponseRelevancy

from app.config import settings


def _wrappers():
    llm = LangchainLLMWrapper(
        ChatOpenAI(
            model=settings.OPENROUTER_MODEL,
            api_key=settings.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            temperature=0,
        )
    )
    emb = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    )
    return llm, emb


async def evaluate(question: str, answer: str, contexts: list[str]) -> dict[str, float | None]:
    llm, emb = _wrappers()
    sample = SingleTurnSample(user_input=question, response=answer, retrieved_contexts=contexts)
    metrics = {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": ResponseRelevancy(llm=llm, embeddings=emb),
        "context_precision": LLMContextPrecisionWithoutReference(llm=llm),
        "context_recall": None,  # needs a ground-truth reference; not available at query time
    }
    results: dict[str, float | None] = {}
    for name, metric in metrics.items():
        if metric is None:
            results[name] = None
            continue
        try:
            results[name] = round(float(await metric.single_turn_ascore(sample)), 4)
        except Exception:
            results[name] = None

    log = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "answer_preview": answer[:120],
        "metrics": results,
    }
    path = Path(settings.EVAL_LOG_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(log) + "\n")
    return results
