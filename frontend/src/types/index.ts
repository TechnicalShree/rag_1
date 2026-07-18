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

export interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: SourceChunk[];
  metrics?: Record<string, number | null>;
}
