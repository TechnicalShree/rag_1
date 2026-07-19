"""Tool-using agent: web search (SerpAPI) + weather (OpenWeatherMap) + RAG,
with per-session memory (full / last-10 window / summary+window)."""
import json

import requests

from app.config import settings
from app.services import document_processor, reranker
from app.services.rag_pipeline import _client

MAX_TOOL_ROUNDS = 5
MEMORY_WINDOW = 10

SYSTEM_PROMPT = """You are a helpful assistant with access to three tools:
1. search_tool: latest news, current facts, recent/external web information.
2. weather_tool: current weather, temperature, humidity, wind, rain for a city.
3. rag_tool: questions about the user's uploaded PDF document.

Rules:
- Pick the right tool for the question; use multiple tools if needed.
- Always give a clear final answer and mention which tool(s) you used at the end.
- If no tool fits, answer directly."""

TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "search_tool",
            "description": "Search Google (via SerpAPI) for latest news, recent facts, or current events.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "weather_tool",
            "description": "Get current weather for a city using OpenWeatherMap.",
            "parameters": {
                "type": "object",
                "properties": {"location": {"type": "string"}},
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "rag_tool",
            "description": "Retrieve relevant passages from the user's uploaded PDF document.",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
]

# ponytail: in-memory sessions; move to redis/db if multi-worker or persistence matters.
_sessions: dict[str, dict] = {}


def _search_tool(query: str) -> str:
    if not settings.SERPAPI_API_KEY:
        return "SERPAPI_API_KEY is missing; search is unavailable."
    r = requests.get(
        "https://serpapi.com/search",
        params={"q": query, "api_key": settings.SERPAPI_API_KEY, "engine": "google"},
        timeout=20,
    )
    if r.status_code != 200:
        return f"Search API error: {r.status_code}"
    data = r.json()
    if box := data.get("answer_box"):
        for key in ("answer", "snippet"):
            if box.get(key):
                return str(box[key])
    snippets = [
        f"- {o.get('title')}: {o.get('snippet', '')}"
        for o in data.get("organic_results", [])[:5]
    ]
    return "\n".join(snippets) or "No results found."


def _weather_tool(location: str) -> str:
    if not settings.OPENWEATHER_API_KEY:
        return "OPENWEATHER_API_KEY is missing; weather is unavailable."
    r = requests.get(
        "https://api.openweathermap.org/data/2.5/weather",
        params={"q": location, "appid": settings.OPENWEATHER_API_KEY, "units": "metric"},
        timeout=20,
    )
    if r.status_code != 200:
        return f"Weather API error: {r.status_code} - {r.text}"
    d = r.json()
    m, w = d.get("main", {}), d.get("wind", {})
    return (
        f"Current weather in {d.get('name', location)}, {d.get('sys', {}).get('country', '')}:\n"
        f"- Condition: {d.get('weather', [{}])[0].get('description', 'unknown')}\n"
        f"- Temperature: {m.get('temp', '?')}°C (feels like {m.get('feels_like', '?')}°C)\n"
        f"- Humidity: {m.get('humidity', '?')}%\n"
        f"- Wind speed: {w.get('speed', '?')} m/s"
    )


def _rag_tool(question: str, document_id: str, sources_out: list) -> str:
    if not document_id:
        return "No PDF has been uploaded in this session."
    candidates = document_processor.search(document_id, question, 10)
    top = reranker.rerank(question, candidates, 4)
    sources_out.extend(top)
    if not top:
        return "No relevant information found in the uploaded PDF."
    return "\n\n".join(f"[Page {c['page']}] {c['text']}" for c in top)


def _trim_leading_tool_msgs(messages: list[dict]) -> list[dict]:
    # a tool message without its preceding assistant tool_call is invalid
    while messages and messages[0].get("role") == "tool":
        messages = messages[1:]
    return messages


def _summarize(existing_summary: str, messages: list[dict]) -> str:
    text = "\n".join(f"{m.get('role')}: {m.get('content') or ''}" for m in messages)
    resp = _client().chat.completions.create(
        model=settings.OPENROUTER_MODEL,
        messages=[
            {
                "role": "user",
                "content": (
                    "You maintain a concise conversation memory.\n\n"
                    f"Existing summary:\n{existing_summary or 'No previous summary.'}\n\n"
                    f"New conversation messages:\n{text}\n\n"
                    "Create an updated concise summary. Preserve important facts, user "
                    "preferences, questions, tool findings, and unresolved tasks. Do not "
                    "add new information."
                ),
            }
        ],
        temperature=0,
    )
    return resp.choices[0].message.content or existing_summary


def chat(session_id: str, message: str, document_id: str = "", memory_mode: str = "summary") -> dict:
    session = _sessions.setdefault(session_id, {"messages": [], "summary": ""})
    history = session["messages"]

    context: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if memory_mode == "full":
        context += history
    elif memory_mode == "window":
        context += _trim_leading_tool_msgs(history[-MEMORY_WINDOW:])
    else:  # summary + last-10 window
        if len(history) > MEMORY_WINDOW:
            session["summary"] = _summarize(session["summary"], history[:-MEMORY_WINDOW])
            session["messages"] = history = history[-MEMORY_WINDOW:]
        if session["summary"]:
            context.append(
                {"role": "system", "content": f"Conversation summary from earlier messages:\n{session['summary']}"}
            )
        context += _trim_leading_tool_msgs(list(history))

    context.append({"role": "user", "content": message})
    new_msgs: list[dict] = [{"role": "user", "content": message}]
    sources: list[dict] = []
    tools_used: list[str] = []

    for _ in range(MAX_TOOL_ROUNDS):
        resp = _client().chat.completions.create(
            model=settings.OPENROUTER_MODEL,
            messages=context,
            tools=TOOL_SPECS,
            temperature=0.2,
        )
        msg = resp.choices[0].message
        if not msg.tool_calls:
            answer = msg.content or ""
            new_msgs.append({"role": "assistant", "content": answer})
            session["messages"].extend(new_msgs)
            return {"answer": answer, "sources": sources, "tools_used": sorted(set(tools_used))}

        assistant_msg = {
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ],
        }
        context.append(assistant_msg)
        new_msgs.append(assistant_msg)

        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments or "{}")
            name = tc.function.name
            tools_used.append(name)
            try:
                if name == "search_tool":
                    result = _search_tool(args.get("query", ""))
                elif name == "weather_tool":
                    result = _weather_tool(args.get("location", ""))
                elif name == "rag_tool":
                    result = _rag_tool(args.get("question", ""), document_id, sources)
                else:
                    result = f"Unknown tool: {name}"
            except Exception as e:
                result = f"Tool error: {e}"
            tool_msg = {"role": "tool", "tool_call_id": tc.id, "content": result}
            context.append(tool_msg)
            new_msgs.append(tool_msg)

    session["messages"].extend(new_msgs)
    return {"answer": "I couldn't finish within the tool-call limit.", "sources": sources, "tools_used": sorted(set(tools_used))}


def clear_session(session_id: str) -> None:
    _sessions.pop(session_id, None)
