"use client";

import Link from "next/link";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { designFont } from "../lib/design-font";
import { SettingsNav } from "./SettingsNav";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";

type Props = {
  heading: string;
  description: string;
  current: string;
  href: string;
  label: string;
} & ({ admin: true; settings?: never } | { settings: true; admin?: never });

export function DevelopmentPage({
  admin,
  heading,
  description,
  current,
  href,
  label,
}: Props) {
  const shared = useWorkspaceIdentity();
  const Heading = admin ? "h1" : "h2";
  if (admin && !shared?.identity)
    return (
      <main>
        <p role="status">{shared?.error || "Checking permissions…"}</p>
      </main>
    );
  if (admin && shared?.identity?.platform_admin !== true)
    return (
      <main>
        <p role="alert">This page is for platform administrators (403).</p>
      </main>
    );

  return (
    <main
      data-design="v2"
      className={
        designFont.variable + (admin ? " mx-auto max-w-7xl p-4 sm:p-8" : "")
      }
    >
      <div className="space-y-6">
        {!admin && <SettingsNav />}
        <div>
          <div className="flex items-center gap-2">
            <Heading
              className={
                admin
                  ? "text-2xl! font-bold tracking-tight"
                  : "text-lg font-bold tracking-tight"
              }
            >
              {heading}
            </Heading>
            {admin && href === "/health" && (
              <span className="shrink-0 rounded-md bg-muted px-2 py-1 font-mono text-xs text-muted-foreground">
                Preview
              </span>
            )}
          </div>
          <p className={admin ? "mt-1 text-sm" : "mt-1 text-xs"}>
            {description}
          </p>
        </div>
        <section
          aria-label="Under development"
          className="space-y-3 rounded-xl border bg-card p-5 shadow-xs"
        >
          <p className="font-semibold">Under development</p>
          <p className="text-sm text-muted-foreground">{current}</p>
          <Link
            className="inline-flex min-h-11 items-center gap-2 font-medium text-primary underline underline-offset-4"
            href={href}
          >
            {label} <ArrowRight aria-hidden size={16} />
          </Link>
        </section>
        <Link
          className="inline-flex min-h-11 items-center gap-2 text-sm hover:underline"
          href="/dashboard"
        >
          <ArrowLeft aria-hidden size={16} /> Back to dashboard
        </Link>
      </div>
    </main>
  );
}
