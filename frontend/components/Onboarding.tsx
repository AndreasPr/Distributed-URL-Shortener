"use client";
import { BrandMark } from "./Brand";
import { useDemoMode } from "../lib/auth/demo-route";
import Link from "next/link";
import { designFont } from "../lib/design-font";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { useEffect, useState } from "react";

// Non-sensitive, tab-only progress. Workspace switching remounts the checklist.
export function Onboarding() {
  const demo = useDemoMode();
  const shared = useWorkspaceIdentity();
  const viewer = !demo && shared?.identity?.role === "viewer";
  const [done, setDone] = useState<string[]>([]);
  useEffect(() => {
    const update = (event: Event) =>
      setDone((previous) => [
        ...new Set([...previous, (event as CustomEvent<string>).detail]),
      ]);
    const reset = () => setDone([]);
    window.addEventListener("onboarding", update);
    window.addEventListener("workspace-changed", reset);
    return () => { window.removeEventListener("onboarding", update); window.removeEventListener("workspace-changed", reset); };
  }, []);
  return (
    <section data-design="v2" aria-label="First-run checklist" className={`${designFont.variable} space-y-3 rounded-xl border bg-card p-4`}>
      <h2 className="text-xl font-semibold flex items-center gap-2"><BrandMark small />Get started</h2>
      {viewer && <p>Your viewer role can read links and analytics, but cannot create links. Ask an owner to change your role if needed.</p>}
      <ul className="space-y-2">
        {[
          ["create", "Create your first link"],
          ["copy", "Copy it"],
          ["analytics", "Open analytics"],
        ].filter(([id]) => !viewer || id !== "create").map(([id, title]) => (
          <li key={id} className="flex min-h-11 items-center gap-3 rounded-lg border bg-background px-3 text-sm">
            <span
              role="img"
              aria-label={done.includes(id) ? "Completed" : "Not completed"}
            >
              {done.includes(id) ? "✓" : "○"}
            </span>{" "}
            {id === "analytics" ? (
              <Link
                className="inline-flex min-h-11 items-center underline"
                href={demo ? "/demo/analytics" : "/analytics"}
                onClick={() => setDone([...done, "analytics"])}
              >
                {title}
              </Link>
            ) : (
              title
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
