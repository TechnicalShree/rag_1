"use client";
import { useState } from "react";
import ChatInterface from "@/components/ChatInterface";
import UploadZone from "@/components/UploadZone";
import { UploadResponse } from "@/types";

export default function Home() {
  const [doc, setDoc] = useState<UploadResponse | null>(null);
  return doc ? <ChatInterface doc={doc} onReset={() => setDoc(null)} /> : <UploadZone onUploaded={setDoc} />;
}
