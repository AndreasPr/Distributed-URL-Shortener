"use client";
import { BrandMark } from "./Brand";
import Link from "next/link";
import { designFont } from "../lib/design-font";
import { Button } from "./ui/button";
export function SystemPage({
  missing = false,
  retry,
  area = "public",
}: {
  area?: "public" | "app" | "auth" | "status";
  missing?: boolean;
  retry?: () => void;
}) {
  const Element =
    (missing && area === "public") || area === "status" ? "div" : "main";
  return (
    <>
      {retry && area === "public" && (
        <a className="skip-content" href="#error-content">
          Skip to content
        </a>
      )}
      <Element
        id={retry ? "error-content" : undefined}
        data-design="v2"
        className={`${designFont.variable} mx-auto flex min-h-80 max-w-2xl flex-col justify-center gap-5 p-4 sm:p-8`}
      >
        {(!missing || area === "app") && <BrandMark />}
        {missing && <span className="font-mono text-sm text-primary">404</span>}
        <h1 className="text-3xl font-extrabold tracking-tight">
          {missing ? "Page not found" : "Something went wrong"}
        </h1>
        <p className={missing ? "text-sm" : undefined}>
          {missing
            ? "We could not find that page. Check the address or choose a destination below."
            : "We couldn’t load this page. Please try again."}
        </p>
        {area === "app" && <p>Press Ctrl+K or ⌘K to find a page.</p>}
        <div className="flex flex-wrap gap-3">
          {retry && (
            <Button className="min-h-11 transition-none" onClick={retry}>
              Try again
            </Button>
          )}
          <Button
            asChild
            variant="outline"
            className="min-h-11 transition-none"
          >
            <Link href="/">Home</Link>
          </Button>
          <Button
            asChild
            variant="outline"
            className="min-h-11 transition-none"
          >
            <Link href="/dashboard">
              {area === "app" ? "Back to dashboard" : "Dashboard"}
            </Link>
          </Button>
        </div>
      </Element>
    </>
  );
}
