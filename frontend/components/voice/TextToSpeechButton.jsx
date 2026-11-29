"use client";

import { Volume2, VolumeX } from "lucide-react";
import { useSpeechSynthesis } from "@/hooks/useSpeechSynthesis";

export default function TextToSpeechButton({ text }) {
  const { isSpeaking, hasSupport, speak, stop } = useSpeechSynthesis();

  if (!hasSupport) return null;

  return (
    <button
      onClick={() => (isSpeaking ? stop() : speak(text))}
      className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
      title={isSpeaking ? "Stop listening to response" : "Read response aloud"}
    >
      {isSpeaking ? (
        <VolumeX className="w-4 h-4 text-indigo-500 animate-pulse" />
      ) : (
        <Volume2 className="w-4 h-4" />
      )}
    </button>
  );
}
