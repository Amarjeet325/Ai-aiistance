"use client";

import { motion } from "framer-motion";

export default function AudioWavePulse({ isListening }) {
  if (!isListening) return null;

  return (
    <div className="flex items-center gap-1 px-3 py-1 bg-red-500/10 dark:bg-red-500/20 border border-red-500/30 rounded-full">
      <span className="w-2 h-2 rounded-full bg-red-500 animate-ping mr-1" />
      <span className="text-xs font-semibold text-red-600 dark:text-red-400 mr-2">
        Listening...
      </span>
      <div className="flex items-center gap-0.5 h-4">
        {[0, 1, 2, 3, 4].map((i) => (
          <motion.span
            key={i}
            className="w-1 bg-red-500 rounded-full"
            animate={{
              height: ["4px", "16px", "6px", "14px", "4px"]
            }}
            transition={{
              duration: 0.8,
              repeat: Infinity,
              delay: i * 0.15,
              ease: "easeInOut"
            }}
          />
        ))}
      </div>
    </div>
  );
}
