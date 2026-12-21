"use client";
import { useId, useState } from "react";
import { ChevronDown, Terminal, User } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../ui/tabs";

export function Panels({
  label,
  names,
  panels,
  code = false,
}: {
  label: string;
  names: string[];
  panels: React.ReactNode[];
  code?: boolean;
}) {
  const studio = label === "Request examples";
  return (
    <Tabs defaultValue="0" className="min-w-0">
      <div
        className={
          studio
            ? "flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-white/10 bg-slate-50/50 dark:bg-white/[0.02] px-4 py-2"
            : code
              ? "flex flex-wrap items-center justify-between gap-3"
              : "flex justify-center"
        }
      >
        {studio && (
          <span className="inline-flex items-center gap-2 text-xs font-semibold">
            <Terminal aria-hidden className="size-4 text-primary" />
            Request examples
          </span>
        )}
        <TabsList
          aria-label={label}
          className={
            studio
              ? "flex flex-wrap h-auto gap-1 bg-transparent border-0 p-0"
              : code
                ? "max-w-full overflow-auto bg-terminal-panel border-terminal-border!"
                : "rounded-xl p-1.5 max-w-full overflow-auto bg-muted dark:bg-paper/5"
          }
        >
          {names.map((name, i) => (
            <TabsTrigger
              key={name}
              value={String(i)}
              className={
                "shrink-0 text-xs font-semibold cursor-pointer transition-colors focus-visible:-outline-offset-4 " +
                (studio
                  ? "px-3 py-1 rounded-md font-mono uppercase data-[state=active]:bg-brand! data-[state=active]:text-paper!"
                  : code
                    ? "text-terminal-muted hover:text-paper data-[state=active]:text-paper data-[state=active]:bg-brand"
                    : "px-4 hover:text-foreground")
              }
            >
              {label === "Plan audience" &&
                (i ? (
                  <Terminal aria-hidden size={15} />
                ) : (
                  <User aria-hidden size={15} />
                ))}
              {name}
            </TabsTrigger>
          ))}
        </TabsList>
        {code && (
          <span className="hidden sm:inline font-mono text-[11px] text-terminal-muted">
            Write access required
          </span>
        )}
      </div>
      {names.map((name, i) => (
        <TabsContent
          key={name}
          value={String(i)}
          className={
            studio ? "m-0 bg-[#0a0b12] p-4 sm:p-6" : code ? "mt-4" : "mt-8"
          }
        >
          {panels[i]}
        </TabsContent>
      ))}
    </Tabs>
  );
}
export function Accordion({ items }: { items: string[][] }) {
  const id = useId();
  const [open, setOpen] = useState(0);
  return (
    <div className="space-y-3">
      {items.map(([question, answer], i) => (
        <div
          key={question}
          className="rounded-lg border bg-card overflow-hidden"
        >
          <h3>
            <button
              type="button"
              onClick={() => setOpen(open === i ? -1 : i)}
              aria-expanded={open === i}
              aria-controls={id + i}
              className="w-full flex items-center justify-between p-4 text-left font-medium text-xs sm:text-sm cursor-pointer focus-visible:-outline-offset-4"
            >
              {question}
              <ChevronDown
                aria-hidden
                className={
                  "size-4 shrink-0 ml-2 transition-transform " +
                  (open === i
                    ? "rotate-180 text-primary"
                    : "text-muted-foreground")
                }
              />
            </button>
          </h3>
          <div
            id={id + i}
            hidden={open !== i}
            className="px-4 pb-4 pt-1 text-xs text-muted-foreground leading-relaxed border-t"
          >
            {answer}
          </div>
        </div>
      ))}
    </div>
  );
}
