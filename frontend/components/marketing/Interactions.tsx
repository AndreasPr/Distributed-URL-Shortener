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
  return (
    <Tabs defaultValue="0" className="min-w-0">
      <div
        className={
          code
            ? "flex flex-wrap items-center justify-between gap-3"
            : "flex justify-center"
        }
      >
        <TabsList
          aria-label={label}
          className={
            code
              ? "max-w-full overflow-auto bg-slate-800 border-slate-700!"
              : "rounded-xl p-1.5 max-w-full overflow-auto bg-slate-100 dark:bg-white/5"
          }
        >
          {names.map((name, i) => (
            <TabsTrigger
              key={name}
              value={String(i)}
              className={
                "shrink-0 text-xs font-semibold cursor-pointer transition-colors focus-visible:-outline-offset-4 " +
                (code
                  ? "text-slate-300 hover:text-white data-[state=active]:text-white " +
                    (i
                      ? "data-[state=active]:bg-indigo-600"
                      : "data-[state=active]:bg-blue-600")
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
          <span className="hidden sm:inline font-mono text-[11px] text-slate-300">
            Write access required
          </span>
        )}
      </div>
      {names.map((name, i) => (
        <TabsContent
          key={name}
          value={String(i)}
          className={code ? "mt-4" : "mt-8"}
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
