"use client";

import { Mic, MicOff } from "lucide-react";
import { cn } from "@/lib/utils";

export default function VoiceInputButton({ isListening, onToggle, disabled }) {
  return (
    <button
      type="button"
      onClick={onToggle}
      disabled={disabled}
      className={cn(
        "relative p-2 rounded-xl transition-all flex items-center justify-center",
        isListening
          ? "bg-red-500 text-white shadow-lg shadow-red-500/30 scale-105"
          : "text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800",
        disabled && "opacity-40 cursor-not-allowed"
      )}
      title={isListening ? "Stop voice listening" : "Start voice input"}
    >
      {isListening ? (
        <>
          <span className="absolute -inset-1 rounded-xl bg-red-400 animate-ping opacity-30" />
          <MicOff className="w-5 h-5 relative z-10" />
        </>
      ) : (
        <Mic className="w-5 h-5" />
      )}
    </button>
  );
}
