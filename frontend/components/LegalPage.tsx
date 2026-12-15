import Link from "next/link";
import { AlertTriangle, FileText } from "lucide-react";
import { Site } from "./marketing/Site";
import { contentFor } from "../lib/content/public-pages";
const policies = [
  "/terms",
  "/privacy",
  "/aup",
  "/cookies",
  "/subprocessors",
  "/abuse",
];
export function LegalPage({
  path,
  sections,
  notice = "Template, not legal advice. Review these terms with the operator before relying on them.",
}: {
  path: string;
  sections: [string, React.ReactNode][];
  notice?: string;
}) {
  const page = contentFor(path);
  return (
    <Site path={path}>
      <div
        id="policy"
        className="w-full max-w-7xl mx-auto py-8 sm:py-12 px-4 sm:px-6 space-y-8"
      >
        <div className="p-4 rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950 text-amber-950 dark:text-amber-200 flex items-start gap-3 shadow-xs">
          <AlertTriangle className="size-5 shrink-0" />
          <div className="space-y-1">
            <strong className="text-sm">Draft policy</strong>
            <p className="text-xs">{notice}</p>
          </div>
        </div>
        <div className="space-y-3 border-b pb-6">
          <h1
            className={
              "text-3xl font-extrabold tracking-tight " +
              (path === "/abuse" ? "" : "sm:text-4xl")
            }
          >
            {page.title}
          </h1>
          <p className="text-xs sm:text-sm leading-relaxed">{page.lead.text}</p>
        </div>
        <nav
          aria-label="Policies"
          className="flex flex-wrap gap-2 pb-2 border-b"
        >
          {policies.map((p) => (
            <Link
              className="inline-flex items-center text-xs font-medium rounded-lg px-3 bg-muted aria-[current]:bg-blue-600 aria-[current]:text-white"
              aria-current={p === path ? "page" : undefined}
              key={p}
              href={p}
            >
              {contentFor(p).title}
            </Link>
          ))}
        </nav>
        <div className="grid lg:grid-cols-4 gap-8 pt-2">
          <nav
            className="lg:sticky top-24 self-start grid text-xs"
            aria-label="Contents"
          >
            <strong className="flex gap-2 uppercase border-b pb-2">
              <FileText size={16} />
              Contents
            </strong>
            {sections.map(([name], i) => (
              <a
                className="flex items-center hover:underline"
                key={name}
                href={"#part-" + i}
              >
                {i + 1}. {name}
              </a>
            ))}
          </nav>
          <div className="lg:col-span-3 space-y-10 text-xs sm:text-sm leading-relaxed">
            {sections.map(([name, body], i) => (
              <section
                key={name}
                tabIndex={-1}
                id={"part-" + i}
                className="space-y-3"
              >
                <h2 className="font-bold text-base sm:text-lg border-b pb-1.5">
                  {i + 1}. {name}
                </h2>
                {body}
              </section>
            ))}
            <a href="#policy" className="inline-flex items-center underline">
              Back to top
            </a>
          </div>
        </div>
      </div>
    </Site>
  );
}
