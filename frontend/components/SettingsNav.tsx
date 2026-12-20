"use client";
import Link from "next/link";
import { useSyncExternalStore } from "react";
import { usePathname } from "next/navigation";
import { useDemoMode } from "../lib/auth/demo-route";
function subscribe(update: () => void) {
  window.addEventListener("hashchange", update);
  window.addEventListener("popstate", update);
  return () => {
    window.removeEventListener("hashchange", update);
    window.removeEventListener("popstate", update);
  };
}

export function SettingsNav() {
  const path = usePathname();
  const demo = useDemoMode();
  const links = demo
    ? [["Appearance", "/demo/settings"]]
    : [
        ["Appearance", "/settings"],
        ["Account", "/account"],
        ["API keys", "/app/keys"],
        ["Webhooks & Events", "/app/settings/webhooks"],
        ["Members", "/app/settings/members"],
        ["Billing & Invoices", "/app/settings/billing"],
        ["Audit", "/app/settings/audit"],
      ];
  const settings = demo ? "/demo/settings" : "/settings";
  if (!demo) links.push(["Usage", settings + "#usage"]);
  const hash = useSyncExternalStore(
    subscribe,
    () => location.hash,
    () => "",
  );
  const current =
    !demo && path === settings && hash === "#usage" ? settings + hash : path;
  return (
    <>
      <h1>Workspace &amp; Platform Settings</h1>
      <nav
        aria-label="Settings sections"
        className="flex flex-wrap gap-2 border-b pb-4"
      >
        {links.map(([label, href]) => {
          const Item =
            path === settings && href.startsWith(settings) ? "a" : Link;
          return (
            <Item
              key={href}
              href={href}
              aria-current={current === href ? "page" : undefined}
              className={`min-h-11 inline-flex items-center rounded-lg px-3 py-2 text-xs font-medium ${current === href ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-accent"}`}
            >
              {label}
            </Item>
          );
        })}
      </nav>
    </>
  );
}
