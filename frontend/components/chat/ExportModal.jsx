"use client";

import { useState } from "react";
import { X, Download, FileText, Check, Code, FileCode } from "lucide-react";
import { chatService } from "@/services/chatService";

export default function ExportModal({ isOpen, onClose, conversationId, conversationTitle }) {
  const [format, setFormat] = useState("markdown");
  const [downloading, setDownloading] = useState(false);
  const [copied, setCopied] = useState(false);

  if (!isOpen) return null;

  const handleDownload = async () => {
    if (!conversationId) return;
    setDownloading(true);
    try {
      const data = await chatService.exportConversation(conversationId, format);
      const blob = new Blob(
        [format === "json" ? JSON.stringify(data, null, 2) : data],
        { type: format === "json" ? "application/json" : "text/plain" }
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${conversationTitle || "chat-export"}.${format === "json" ? "json" : format === "markdown" ? "md" : "txt"}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Export failed:", err);
    } finally {
      setDownloading(false);
    }
  };

  const handleCopy = async () => {
    if (!conversationId) return;
    try {
      const data = await chatService.exportConversation(conversationId, format);
      const text = format === "json" ? JSON.stringify(data, null, 2) : data;
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error("Failed to copy export:", err);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="w-full max-w-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-2xl">
        <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <Download className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
            <h3 className="font-semibold text-lg text-slate-900 dark:text-slate-100">
              Export Conversation
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="py-4 space-y-4">
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Choose your preferred export format for{" "}
            <span className="font-medium text-slate-900 dark:text-slate-200">
              "{conversationTitle || "Current Conversation"}"
            </span>
            :
          </p>

          <div className="grid grid-cols-3 gap-3">
            {[
              { id: "markdown", label: "Markdown", icon: FileCode, ext: ".md" },
              { id: "json", label: "JSON", icon: Code, ext: ".json" },
              { id: "txt", label: "Plain Text", icon: FileText, ext: ".txt" }
            ].map((f) => {
              const Icon = f.icon;
              const isSelected = format === f.id;
              return (
                <button
                  key={f.id}
                  onClick={() => setFormat(f.id)}
                  className={`flex flex-col items-center justify-center p-3 rounded-xl border text-center transition-all ${
                    isSelected
                      ? "border-indigo-600 bg-indigo-50/50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400 font-semibold shadow-sm"
                      : "border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/50"
                  }`}
                >
                  <Icon className="w-5 h-5 mb-1.5" />
                  <span className="text-xs">{f.label}</span>
                  <span className="text-[10px] text-slate-400">{f.ext}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200 dark:border-slate-800">
          <button
            onClick={handleCopy}
            className="px-4 py-2 rounded-xl text-sm font-medium border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 transition-colors flex items-center gap-1.5"
          >
            {copied ? (
              <>
                <Check className="w-4 h-4 text-emerald-500" />
                <span>Copied</span>
              </>
            ) : (
              <span>Copy to Clipboard</span>
            )}
          </button>
          <button
            onClick={handleDownload}
            disabled={downloading}
            className="px-4 py-2 rounded-xl text-sm font-medium bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white shadow-md shadow-indigo-500/20 transition-all flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" />
            <span>{downloading ? "Exporting..." : "Download File"}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
