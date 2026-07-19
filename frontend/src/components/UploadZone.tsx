"use client";
import { useState } from "react";
import { uploadPdf } from "@/lib/api";
import { UploadResponse } from "@/types";

export default function UploadZone({ onUploaded }: { onUploaded: (r: UploadResponse) => void }) {
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  async function handleFile(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      onUploaded(await uploadPdf(file, description));
    } catch (e: any) {
      setError(e.message || "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto mt-16 max-w-xl space-y-4">
      <h1 className="text-center text-3xl font-bold">Single-Source Retrieval</h1>
      <p className="text-center text-slate-400">
        Upload one PDF, then ask questions answered strictly from it — with cited sources.
      </p>
      <input
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        placeholder="Short description (optional)"
        className="w-full rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 outline-none focus:border-blue-500"
      />
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFile(e.dataTransfer.files[0]);
        }}
        className={`flex h-44 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed transition-colors ${
          dragging ? "border-blue-400 bg-blue-500/10" : "border-slate-700 hover:border-slate-500"
        }`}
      >
        <input
          type="file"
          accept="application/pdf"
          className="hidden"
          disabled={busy}
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
        {busy ? (
          <span className="animate-pulse text-blue-400">Processing &amp; indexing PDF…</span>
        ) : (
          <>
            <span className="text-lg">📄 Drop a PDF here or click to browse</span>
            <span className="mt-1 text-sm text-slate-500">Max 50 MB</span>
          </>
        )}
      </label>
      {error && <p className="text-center text-red-400">{error}</p>}
      <button
        onClick={() =>
          onUploaded({ document_id: "", filename: "", chunk_count: 0, suggestions: [], topics: [] })
        }
        className="mx-auto block text-sm text-slate-400 underline hover:text-white"
      >
        Skip upload — chat with the agent (search + weather only)
      </button>
    </div>
  );
}
