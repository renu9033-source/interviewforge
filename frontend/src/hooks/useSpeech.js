import { useCallback, useRef, useState } from "react";

// Browser speech recognition (Chrome, Edge, Safari). Free, no server cost.
const SpeechAPI =
  typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;

export function useSpeech(onFinal) {
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const recRef = useRef(null);
  const startedAt = useRef(0);
  const elapsed = useRef(0);
  const onFinalRef = useRef(onFinal);
  onFinalRef.current = onFinal;

  const start = useCallback(() => {
    if (!SpeechAPI || recRef.current) return;
    const rec = new SpeechAPI();
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = "en-US";
    rec.onresult = (event) => {
      let finalChunk = "";
      let interimChunk = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const r = event.results[i];
        if (r.isFinal) finalChunk += r[0].transcript + " ";
        else interimChunk += r[0].transcript;
      }
      if (finalChunk) onFinalRef.current?.(finalChunk);
      setInterim(interimChunk);
    };
    rec.onend = () => {
      recRef.current = null;
      setListening(false);
      setInterim("");
    };
    rec.onerror = () => {
      recRef.current = null;
      setListening(false);
    };
    rec.start();
    recRef.current = rec;
    startedAt.current = Date.now();
    setListening(true);
  }, []);

  const stop = useCallback(() => {
    if (recRef.current) recRef.current.stop();
    if (startedAt.current) {
      elapsed.current += (Date.now() - startedAt.current) / 1000;
      startedAt.current = 0;
    }
  }, []);

  const reset = useCallback(() => {
    elapsed.current = 0;
    setInterim("");
  }, []);

  return {
    supported: !!SpeechAPI,
    listening,
    interim,
    start,
    stop,
    reset,
    getDuration: () => elapsed.current,
  };
}
