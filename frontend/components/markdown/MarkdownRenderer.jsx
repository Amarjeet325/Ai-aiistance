"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import CodeBlock from "./CodeBlock";

export default function MarkdownRenderer({ content }) {
  if (!content) return null;

  return (
    <div className="prose prose-slate dark:prose-invert max-w-none text-sm md:text-base leading-relaxed break-words">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ node, inline, className, children, ...props }) {
            const match = /language-(\w+)/.exec(className || "");
            const codeString = String(children).replace(/\n$/, "");
            if (!inline && match) {
              return <CodeBlock language={match[1]} value={codeString} />;
            } else if (!inline && codeString.includes("\n")) {
              return <CodeBlock language="text" value={codeString} />;
            }
            return (
              <code
                className="px-1.5 py-0.5 rounded-md bg-slate-200 dark:bg-slate-800 text-purple-700 dark:text-purple-300 font-mono text-xs md:text-sm font-medium"
                {...props}
              >
                {children}
              </code>
            );
          },
          table({ children }) {
            return (
              <div className="overflow-x-auto my-4 rounded-xl border border-slate-300 dark:border-slate-800 shadow-sm">
                <table className="w-full text-left text-xs md:text-sm divide-y divide-slate-200 dark:divide-slate-800">
                  {children}
                </table>
              </div>
            );
          },
          th({ children }) {
            return (
              <th className="px-4 py-2.5 bg-slate-100 dark:bg-slate-800/80 font-semibold text-slate-800 dark:text-slate-200">
                {children}
              </th>
            );
          },
          td({ children }) {
            return (
              <td className="px-4 py-2 text-slate-700 dark:text-slate-300 border-t border-slate-200/60 dark:border-slate-800/60">
                {children}
              </td>
            );
          },
          blockquote({ children }) {
            return (
              <blockquote className="my-3 pl-4 border-l-4 border-indigo-500 bg-indigo-50/50 dark:bg-indigo-950/20 py-2 rounded-r-lg italic text-slate-700 dark:text-slate-300">
                {children}
              </blockquote>
            );
          },
          a({ href, children }) {
            return (
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-indigo-600 dark:text-indigo-400 hover:underline inline-flex items-center gap-0.5"
              >
                {children}
              </a>
            );
          },
          ul({ children }) {
            return <ul className="list-disc pl-5 my-2 space-y-1">{children}</ul>;
          },
          ol({ children }) {
            return <ol className="list-decimal pl-5 my-2 space-y-1">{children}</ol>;
          },
          h1({ children }) {
            return <h1 className="text-xl md:text-2xl font-bold mt-4 mb-2 tracking-tight">{children}</h1>;
          },
          h2({ children }) {
            return <h2 className="text-lg md:text-xl font-bold mt-3 mb-2 tracking-tight">{children}</h2>;
          },
          h3({ children }) {
            return <h3 className="text-base md:text-lg font-semibold mt-2.5 mb-1.5">{children}</h3>;
          }
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
