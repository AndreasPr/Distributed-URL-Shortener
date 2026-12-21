"use client";

import { Check, Copy } from "lucide-react";
import { useEffect, useState } from "react";

export function CodePanel({
  title,
  code,
  caption,
}: {
  title: string;
  code: string;
  caption?: boolean;
}) {
  const Heading = caption ? "span" : "h2";
  const [status, setStatus] = useState("");
  const copied = status === "Copied";
  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setStatus(""), 2000);
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setStatus("Copied");
    } catch {
      setStatus("Copy unavailable. Select the code and copy it manually.");
    }
  }

  return (
    <section className="min-w-0 rounded-xl border">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10">
        <Heading>{title}</Heading>
        <button
          onClick={copy}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded-md px-2 text-xs"
        >
          {copied ? (
            <Check aria-hidden size={14} className="text-emerald-400" />
          ) : (
            <Copy aria-hidden size={14} />
          )}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre tabIndex={0} aria-label={title}>
        <code>{code}</code>
      </pre>
      <p role="status" className={copied ? "sr-only" : ""}>
        {status}
      </p>
    </section>
  );
}
