"use client";
import { useState } from "react";
import Link from "next/link";
import { Button } from "../ui/button";
import { posts } from "../../lib/content/posts";
export function Articles() {
  const [category, set] = useState("All");
  return (
    <>
      <div className="flex flex-wrap justify-center gap-1.5 pt-2">
        {["All", ...posts.map((p) => p.category)].map((name) => (
          <Button
            className="rounded-md px-3 py-1 text-xs font-medium"
            key={name}
            variant={category === name ? "default" : "outline"}
            aria-pressed={category === name}
            onClick={() => set(name)}
          >
            {name}
          </Button>
        ))}
      </div>
      <div className="space-y-4">
        {posts
          .filter((p) => category === "All" || p.category === category)
          .map((p) => (
            <Link
              key={p.slug}
              href={p.path}
              className="block panel p-6 space-y-3 group hover:border-blue-500/50! transition-colors"
            >
              <span className="text-xs text-muted-foreground">
                {p.category}
              </span>
              <h2 className="text-lg font-bold group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors">
                {p.title}
              </h2>
              <p className="text-xs text-muted-foreground leading-relaxed">
                {p.lead.text}
              </p>
              <div className="flex justify-between border-t pt-2 text-xs">
                <span>Engineering notes</span>
                <span className="font-semibold text-primary">
                  Read article →
                </span>
              </div>
            </Link>
          ))}
      </div>
    </>
  );
}
export function Share() {
  const [message, set] = useState("Share");
  return (
    <Button
      variant="outline"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(location.href);
          set("Link copied");
        } catch {
          set("Copy the address above");
        }
      }}
    >
      {message}
    </Button>
  );
}
