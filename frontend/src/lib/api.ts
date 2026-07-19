import { ChatResponse, MemoryMode, QueryResponse, UploadResponse } from "@/types";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error((await res.json().catch(() => null))?.detail || res.statusText);
  return res.json();
}

export async function uploadPdf(file: File, description: string): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("description", description);
  return json(await fetch(`${API}/api/upload`, { method: "POST", body: form }));
}

export async function query(document_id: string, question: string): Promise<QueryResponse> {
  return json(
    await fetch(`${API}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id, question }),
    })
  );
}

export async function chat(
  session_id: string,
  message: string,
  document_id: string,
  memory_mode: MemoryMode
): Promise<ChatResponse> {
  return json(
    await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id, message, document_id, memory_mode }),
    })
  );
}

export async function clearChat(session_id: string): Promise<void> {
  await fetch(`${API}/api/chat/${session_id}`, { method: "DELETE" });
}

export async function evaluate(
  document_id: string,
  question: string,
  answer: string,
  contexts: string[]
): Promise<{ metrics: Record<string, number | null> }> {
  return json(
    await fetch(`${API}/api/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id, question, answer, contexts }),
    })
  );
}
