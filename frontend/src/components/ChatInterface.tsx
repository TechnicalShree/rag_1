"use client";
import { useEffect, useRef, useState } from "react";
import { evaluate, query } from "@/lib/api";
import { useSpeech } from "@/hooks/useSpeech";
import { Message, UploadResponse } from "@/types";

export default function ChatInterface({ doc, onReset }: { doc: UploadResponse; onReset: () => void }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const { listening, toggleListening, speak, stopSpeaking } = useSpeech((t) => ask(t));

  useEffect(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), [messages]);

  async function ask(question: string) {
    const q = question.trim();
    if (!q || busy) return;
    setInput("");
    setBusy(true);
    setMessages((m) => [...m, { role: "user", content: q }]);
    try {
      const res = await query(doc.document_id, q);
      setMessages((m) => [...m, { role: "assistant", content: res.answer, sources: res.sources }]);
    } catch (e: any) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${e.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  async function runEval(i: number) {
    const msg = messages[i];
    const q = messages[i - 1]?.content;
    if (!msg.sources || !q) return;
    const { metrics } = await evaluate(doc.document_id, q, msg.content, msg.sources.map((s) => s.text));
    setMessages((m) => m.map((x, j) => (j === i ? { ...x, metrics } : x)));
  }

  return (
    <div className="mx-auto flex h-screen max-w-3xl flex-col p-4">
      <header className="mb-3 flex items-center justify-between border-b border-slate-800 pb-3">
        <div>
          <h1 className="font-semibold">{doc.filename}</h1>
          <p className="text-xs text-slate-500">{doc.chunk_count} chunks indexed</p>
        </div>
        <button onClick={onReset} className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800">
          New document
        </button>
      </header>

      {doc.topics.length > 0 && (
        <div className="mb-2 flex flex-wrap gap-2">
          {doc.topics.map((t) => (
            <span key={t} className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-300">
              {t}
            </span>
          ))}
        </div>
      )}

      <div className="flex-1 space-y-4 overflow-y-auto py-2">
        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="text-sm text-slate-500">Try asking:</p>
            {doc.suggestions.map((s) => (
              <button
                key={s}
                onClick={() => ask(s)}
                className="block w-full rounded-lg border border-slate-800 px-4 py-2 text-left text-sm text-slate-300 hover:border-blue-500"
              >
                {s}
              </button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "flex justify-end" : ""}>
            <div
              className={`max-w-[85%] rounded-xl px-4 py-3 ${
                m.role === "user" ? "bg-blue-600" : "bg-slate-900 border border-slate-800"
              }`}
            >
              <p className="whitespace-pre-wrap text-sm leading-relaxed">{m.content}</p>
              {m.role === "assistant" && (
                <div className="mt-2 flex gap-3 text-xs text-slate-400">
                  <button onClick={() => speak(m.content)} className="hover:text-white">🔊 Listen</button>
                  <button onClick={stopSpeaking} className="hover:text-white">⏹ Stop</button>
                  {m.sources && !m.metrics && (
                    <button onClick={() => runEval(i)} className="hover:text-white">📊 Evaluate (RAGAS)</button>
                  )}
                </div>
              )}
              {m.metrics && (
                <p className="mt-2 text-xs text-emerald-400">
                  {Object.entries(m.metrics)
                    .filter(([, v]) => v !== null)
                    .map(([k, v]) => `${k}: ${v}`)
                    .join(" · ")}
                </p>
              )}
              {m.sources && m.sources.length > 0 && (
                <details className="mt-2 text-xs text-slate-400">
                  <summary className="cursor-pointer">Sources ({m.sources.length})</summary>
                  {m.sources.map((s, j) => (
                    <div key={j} className="mt-2 rounded border border-slate-800 bg-slate-950 p-2">
                      <span className="font-medium text-slate-300">Page {s.page}</span> · score {s.score.toFixed(3)}
                      <p className="mt-1">{s.text}</p>
                    </div>
                  ))}
                </details>
              )}
            </div>
          </div>
        ))}
        {busy && <p className="animate-pulse text-sm text-slate-500">Thinking…</p>}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(input);
        }}
        className="mt-2 flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about the document…"
          className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 outline-none focus:border-blue-500"
        />
        <button
          type="button"
          onClick={toggleListening}
          className={`rounded-lg border px-3 ${listening ? "border-red-500 text-red-400 animate-pulse" : "border-slate-700"}`}
          title="Voice input"
        >
          🎤
        </button>
        <button disabled={busy} className="rounded-lg bg-blue-600 px-4 py-2 font-medium disabled:opacity-50">
          Send
        </button>
      </form>
    </div>
  );
}
