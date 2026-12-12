"use client";

import { motion } from "framer-motion";

export default function StreamingCursor() {
  return (
    <motion.span
      className="inline-block w-2 h-4 ml-1 bg-gradient-to-t from-indigo-500 to-purple-500 rounded-sm align-middle"
      animate={{ opacity: [1, 0, 1] }}
      transition={{ duration: 0.7, repeat: Infinity, ease: "easeInOut" }}
    />
  );
}
