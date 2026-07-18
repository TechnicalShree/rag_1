"use client";
import { useCallback, useRef, useState } from "react";

// ponytail: browser Web Speech API covers both STT and TTS — no backend /api/tts needed.
export function useSpeech(onTranscript: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const recRef = useRef<any>(null);

  const toggleListening = useCallback(() => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) return alert("Speech recognition is not supported in this browser.");
    if (listening) {
      recRef.current?.stop();
      setListening(false);
      return;
    }
    const rec = new SR();
    rec.lang = "en-US";
    rec.interimResults = false;
    rec.onresult = (e: any) => onTranscript(e.results[0][0].transcript);
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    recRef.current = rec;
    rec.start();
    setListening(true);
  }, [listening, onTranscript]);

  const speak = useCallback((text: string) => {
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text));
  }, []);

  const stopSpeaking = useCallback(() => window.speechSynthesis.cancel(), []);

  return { listening, toggleListening, speak, stopSpeaking };
}
