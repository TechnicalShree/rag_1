# Single-Source Retrieval

RAG-based PDF question-answering assistant. Upload one PDF, ask questions (typed or spoken), and get answers grounded strictly in that document with the exact source chunks and page numbers cited.

## Architecture

- **Ingestion**: PDF → page-aware overlapping chunks (1000/200) → local embeddings (`all-MiniLM-L6-v2`) → FAISS index persisted per `document_id`.
- **Query**: question → embed → FAISS top-10 → cross-encoder re-rank (`ms-marco-MiniLM-L-6-v2`) top-4 → prompt → LLM via **OpenRouter** (Gemini 2.5 Flash) → answer + cited sources.
- **Extras**: auto topic extraction and suggested questions per document, browser-native voice input/output (Web Speech API), on-demand **RAGAS** evaluation (faithfulness, answer relevancy, context precision) logged to JSONL.

## Agent Mode

`/api/chat` runs a **tool-using agent** (OpenAI-style function calling via OpenRouter) that picks between three tools per question:

- 🔎 `search_tool` — current web info via **SerpAPI**
- 🌦 `weather_tool` — live weather via **OpenWeatherMap**
- 📚 `rag_tool` — retrieval from the uploaded PDF (FAISS + reranker)

Each chat session (`session_id`) keeps memory server-side, with three selectable strategies (dropdown in the UI):

| `memory_mode` | Behavior |
|---|---|
| `full` | Sends the entire conversation every turn |
| `window` | Sends only the last 10 messages (tool calls count as messages) |
| `summary` | Summarizes older messages with the LLM, sends summary + last 10 (default) |

Missing `SERPAPI_API_KEY` / `OPENWEATHER_API_KEY` degrade gracefully — the tool reports it's unavailable and the agent says so.

## Prerequisites

- Python 3.11+, Node 20+ (or just Docker)
- An [OpenRouter](https://openrouter.ai) API key

## Setup

### Backend

```bash
cd backend
cp .env.example .env        # put your OPENROUTER_API_KEY here
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://localhost:8000/docs. First run downloads the embedding/reranker models (~150 MB).

### Frontend

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

Open http://localhost:3000.

### Docker (one command)

```bash
cp backend/.env.example backend/.env   # add your key first
docker compose up --build
```

## API

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/api/upload` | POST | PDF + description → `document_id`, chunk count, topics, suggestions |
| `/api/query` | POST | `{document_id, question}` → answer + cited source chunks (plain RAG, no agent) |
| `/api/chat` | POST | `{session_id, message, document_id?, memory_mode?}` → agent answer + sources + tools used |
| `/api/chat/{session_id}` | DELETE | Clear a chat session's memory |
| `/api/suggestions` | POST | Question suggestions for a document |
| `/api/topics` | POST | Topic list for a document |
| `/api/evaluate` | POST | RAGAS scoring of a (question, answer, contexts) triple |
| `/docs` | GET | Swagger UI |

## Environment Variables

### `backend/.env`

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENROUTER_API_KEY` | Yes | — | OpenRouter API key |
| `OPENROUTER_MODEL` | No | `google/gemini-2.5-flash` | LLM used for generation, agent & RAGAS judging |
| `SERPAPI_API_KEY` | No | — | Enables the web-search tool |
| `OPENWEATHER_API_KEY` | No | — | Enables the weather tool |
| `ALLOWED_ORIGINS` | No | `http://localhost:3000` | Comma-separated CORS origins |
| `FAISS_INDEX_PATH` | No | `./faiss_index` | Vector index storage dir |
| `EVAL_LOG_PATH` | No | `./logs/ragas_eval.jsonl` | RAGAS log file |
| `LOG_LEVEL` | No | `INFO` | Log level |

### `frontend/.env.local`

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL |

## Evaluation

Click "📊 Evaluate (RAGAS)" under any answer in the UI (or POST `/api/evaluate`). Each run appends a JSON line to `backend/logs/ragas_eval.jsonl` with faithfulness, answer relevancy, and context precision. `context_recall` is null (needs ground-truth references).

## Tests

```bash
cd backend && python -m pytest tests/ -v
```

## Notes

- Voice input/output uses the browser Web Speech API — no backend TTS endpoint or cost.
- LangChain was skipped in favor of the plain OpenAI SDK pointed at OpenRouter (fewer deps, same result); RAGAS still uses its LangChain wrappers internally.
