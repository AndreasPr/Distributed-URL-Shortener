"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X, ArrowRight } from "lucide-react";
import { useRef, useState } from "react";
import { SessionLink } from "../SessionLink";
import { ThemeToggle } from "../ThemeToggle";
import { Mark } from "./Mark";

const links = [
  ["Features", "/features"],
  ["QR Codes", "/qr-codes"],
  ["Link in Bio", "/#bio"],
  ["Use Cases", "/use-cases"],
  ["Developers", "/developers"],
  ["Pricing", "/pricing"],
  ["Docs", "/docs"],
];
const support = [
  ["Blog", "/blog"],
  ["About", "/about"],
  ["Changelog", "/changelog"],
  ["Contact", "/contact"],
  ["Security", "/security"],
  ["Report Abuse", "/abuse"],
];
export function MarketingHeader() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  function close() {
    setOpen(false);
    trigger.current?.focus();
  }
  function nav(items: string[][]) {
    return items.map(([label, href]) => (
      <Link
        key={href}
        href={href}
        onClick={() => setOpen(false)}
        aria-current={path === href ? "page" : undefined}
        className="inline-flex items-center whitespace-nowrap hover:text-foreground dark:hover:text-paper aria-[current]:font-semibold aria-[current]:text-primary"
      >
        {label}
      </Link>
    ));
  }
  return (
    <header
      className="sticky top-0 z-40 w-full border-b border-divider bg-paper/95 dark:bg-background/95 backdrop-blur-md"
      onKeyDown={(e) => {
        if (!open) return;
        if (e.key === "Escape") {
          e.preventDefault();
          close();
        }
        if (e.key === "Tab") {
          const nodes = Array.from(
            e.currentTarget.querySelectorAll<HTMLElement>("a,button"),
          ).filter((el) => el.getClientRects().length);
          const first = nodes[0],
            last = nodes[nodes.length - 1];
          if (e.shiftKey && e.target === first) {
            e.preventDefault();
            last.focus();
          }
          if (!e.shiftKey && e.target === last) {
            e.preventDefault();
            first.focus();
          }
        }
      }}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-1 sm:gap-4">
        <Link
          href="/"
          aria-label="Relaymark home"
          className="group brand-name"
        >
          <Mark />
          <span>Relaymark</span>
        </Link>
        <nav
          aria-label="Main navigation"
          className="hidden lg:flex gap-4 xl:gap-6 text-xs font-medium text-muted-foreground"
        >
          {nav(links)}
        </nav>
        <div className="flex items-center gap-1 sm:gap-3 text-xs font-medium">
          <ThemeToggle />
          <div className="session hidden sm:flex">
            <SessionLink marketing />
          </div>
          <Link
            className="action px-2 sm:px-4 max-[359px]:hidden"
            href="/dashboard"
          >
            <span className="hidden xl:inline">Open </span>Console{" "}
            <ArrowRight className="hidden sm:block size-3.5" />
          </Link>
          <button
            ref={trigger}
            className="lg:hidden size-11 grid place-items-center rounded-lg border hover:bg-muted"
            aria-label="Public menu"
            aria-expanded={open}
            aria-controls="mobile-navigation"
            onClick={() => setOpen(!open)}
          >
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
      <nav
        id="mobile-navigation"
        aria-label="Public navigation"
        hidden={!open}
        className="lg:hidden border-t px-5 py-3 text-sm max-h-[calc(100dvh-4rem)] overflow-auto"
      >
        <div className="grid gap-1">{nav(links)}</div>
        <p className="text-xs font-semibold mt-2">Company &amp; Support</p>
        <div className="flex flex-wrap gap-x-4 text-xs">
          {nav(support)}
          {open && <SessionLink marketing />}
          <Link href="/dashboard">Console</Link>
        </div>
      </nav>
    </header>
  );
}
