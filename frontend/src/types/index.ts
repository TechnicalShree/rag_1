export interface UploadResponse {
  document_id: string;
  filename: string;
  chunk_count: number;
  suggestions: string[];
  topics: string[];
}

export interface SourceChunk {
  text: string;
  page: number;
  score: number;
}

export interface QueryResponse {
  answer: string;
  sources: SourceChunk[];
}

export type MemoryMode = "full" | "window" | "summary";

export interface ChatResponse {
  answer: string;
  sources: SourceChunk[];
  tools_used: string[];
}

export interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: SourceChunk[];
  metrics?: Record<string, number | null>;
  tools_used?: string[];
}
