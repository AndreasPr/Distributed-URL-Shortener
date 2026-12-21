"use client";
import "./app-shell.css";
import { UsageContext, SidebarUsage, useShellUsage } from "./SidebarUsage";
import { LinkActions } from "./LinkActions";
import dynamic from "next/dynamic";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, useRef, useSyncExternalStore } from "react";
import {
  LayoutDashboard,
  Users,
  ScrollText,
  Link2,
  Bot,
  Webhook,
  CreditCard,
  ChartNoAxesCombined,
  ShieldCheck,
  KeyRound,
  Settings,
  Activity,
  Menu,
  Search,
  Palette,
  Plus,
  X,
  BookOpen,
  UserRound,
  Info,
} from "lucide-react";
import { BrandMark } from "./Brand";
import { Dialog as Drawer } from "radix-ui";

import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogTrigger,
} from "./ui/dialog";
import {
  Command,
  CommandInput,
  CommandList,
  CommandEmpty,
  CommandGroup,
  CommandItem,
} from "./ui/command";
import { useWorkspaceSwitcher } from "./WorkspaceSwitcher";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { ConsoleTheme, ShellAccountMenu } from "./ShellAccountMenu";
import { designFont } from "../lib/design-font";
const ShortenForm = dynamic(() => import("./ShortenForm"), {
  loading: () => <p role="status">Loading form…</p>,
});
const desktopQuery = "(min-width: 64rem)";
function isDesktop() {
  return window.matchMedia(desktopQuery).matches;
}
function subscribeDesktop(notify: () => void) {
  const query = window.matchMedia(desktopQuery);
  query.addEventListener("change", notify);
  return () => query.removeEventListener("change", notify);
}
const adminPreviews = [
  {
    href: "/app/admin/overview",
    label: "Admin overview",
    icon: LayoutDashboard,
  },
  { href: "/app/admin/customers", label: "Customers", icon: Users },
];
const pages = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/links", label: "Links", icon: Link2 },
  { href: "/app/bio", label: "Bio page", icon: Link2 },
  { href: "/analytics", label: "Analytics", icon: ChartNoAxesCombined },
  { href: "/app/mcp", label: "AI Agent MCP", icon: Bot },
  { href: "/flagged", label: "Review queue", icon: ShieldCheck },
  { href: "/app/admin/flags", label: "Feature controls", icon: ShieldCheck },
  { href: "/app/keys", label: "API keys", icon: KeyRound },
  {
    href: "/app/settings/webhooks",
    label: "Webhooks & Events",
    icon: Webhook,
    soon: true,
  },
  { href: "/app/settings/members", label: "Members", icon: Users },
  {
    href: "/app/settings/billing",
    label: "Billing & Invoices",
    icon: CreditCard,
    soon: true,
  },
  { href: "/app/settings/audit", label: "Workspace audit", icon: ScrollText },
  { href: "/account", label: "Account", icon: UserRound },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/health", label: "Health", icon: Activity },
  { href: "/design", label: "Design system", icon: Palette },
];
export default function WorkspaceFrame({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const demo = pathname === "/demo" || pathname.startsWith("/demo/");
  const pathFor = (href: string) =>
    demo ? "/demo" + (href === "/" ? "" : href) : href;
  const shared = useWorkspaceIdentity();
  const screen = pages.some(
    ({ href }) =>
      !["/analytics", "/design", "/health"].includes(href) &&
      pathname === pathFor(href),
  );
  const visiblePages = pages
    .filter(
      (page) =>
        !demo ||
        (!page.soon &&
          ![
            "/app/settings/members",
            "/app/settings/audit",
            "/account",
          ].includes(page.href)),
    )
    .filter(
      (page) =>
        !["/flagged", "/app/admin/flags"].includes(page.href) ||
        demo ||
        shared?.identity?.platform_admin === true,
    );
  const [codes, setCodes] = useState<string[]>([]);
  const [creating, setCreating] = useState(false);
  const trigger = useRef<HTMLElement | null>(null);
  const canCreate =
    demo || (!!shared?.identity && shared.identity.role !== "viewer");
  const [utmMode, setUtmMode] = useState(false);
  function create() { openForm(false); }
  function openForm(utm: boolean) {
    setUtmMode(utm);
    trigger.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    setCreating(true);
    if (pathname !== pathFor("/dashboard") && pathname !== pathFor("/links"))
      router.push(pathFor("/dashboard"));
  }

  const scope = { "data-design": "v2" };
  const font = designFont.variable;
  const [generation, setGeneration] = useState(0);
  useEffect(() => {
    const change = () => {
      setCreating(false);
      setCodes([]);
      setGeneration((v) => v + 1);
    };
    window.addEventListener("workspace-changed", change);
    return () => window.removeEventListener("workspace-changed", change);
  }, []);
  const [menu, setMenu] = useState(false);
  const [command, setCommand] = useState(false);
  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommand((value) => !value);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);
  const desktop = useSyncExternalStore(
    subscribeDesktop,
    isDesktop,
    () => false,
  );
  useEffect(() => {
    const query = window.matchMedia(desktopQuery);
    const reset = () => setMenu(false);
    query.addEventListener("change", reset);
    return () => query.removeEventListener("change", reset);
  }, []);
  const usage = useShellUsage(demo ? "sample" : shared?.identity?.workspace_id);
  const { workspaceName, plan, picker } = useWorkspaceSwitcher(demo, codes.length);
  const close = () => setMenu(false);
  const section = pathname.includes("/links/")
    ? "Link Details"
    : ([...pages, ...adminPreviews].find((p) => pathname === pathFor(p.href))
        ?.label ?? "Overview");
  const sidebar = (
    <aside
      {...scope}
      className={
        font +
        " console-sidebar fixed inset-y-0 left-0 z-50 flex w-64 flex-col justify-between border-r border-slate-200 bg-white! text-slate-900! dark:border-white/10 dark:bg-[#0a0b12]! dark:text-slate-100!"
      }
    >
      {!desktop && <Drawer.Title className="sr-only">Navigation</Drawer.Title>}
      <div className="flex flex-col gap-4 border-b border-slate-100 p-4 dark:border-white/5">
        <div className="flex items-center justify-between">
          <Link
            href="/"
            aria-label="Relaymark"
            className="group flex items-center gap-2"
            onClick={close}
          >
            <BrandMark />
            <span className="flex flex-col">
              <span className="text-sm font-bold tracking-tight transition-colors group-hover:text-blue-600 dark:group-hover:text-blue-400">
                Relaymark
              </span>
              <span className="font-mono text-[10px] leading-none text-slate-600 dark:text-slate-400">
                Console
              </span>
            </span>
          </Link>
          {!desktop && (
            <Drawer.Close
              aria-label="Close menu"
              className="rounded-md p-1.5 text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
            >
              <X size={16} />
            </Drawer.Close>
          )}
        </div>
        {picker}
      </div>
      <nav
        aria-label="Main navigation"
        className="min-h-0 flex-1 space-y-1 overflow-y-auto p-3"
      >
        <p className="px-2 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">
          Infrastructure Navigation
        </p>
        {visiblePages
          .filter(
            (p) =>
              !["/account", "/health", "/flagged", "/app/admin/flags"].includes(
                p.href,
              ),
          )
          .map(({ href, label, icon: Icon, soon }) => (
            <Link
              key={href}
              prefetch={false}
              href={pathFor(href)}
              onClick={close}
              aria-current={
                pathname === pathFor(href)
                  ? "page"
                  : href === "/links" && pathname.startsWith(pathFor("/links/"))
                    ? "location"
                    : undefined
              }
              className="flex items-center justify-between rounded-lg px-3 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100 hover:text-slate-900 aria-[current=page]:bg-blue-50 aria-[current=page]:font-semibold aria-[current=page]:text-primary dark:text-slate-300 dark:hover:bg-white/5 dark:hover:text-white dark:aria-[current=page]:bg-blue-950/40 dark:aria-[current=page]:text-primary aria-[current=location]:bg-blue-50 aria-[current=location]:font-semibold aria-[current=location]:text-primary dark:aria-[current=location]:bg-blue-950/40"
            >
              <span className="flex min-w-0 items-center gap-2.5">
                <Icon size={16} />
                {label}
              </span>
              {soon && (
                <span className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                  Soon
                </span>
              )}
              {href === "/links" && codes.length > 0 && (
                <span
                  aria-hidden="true"
                  title="Loaded links"
                  className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600 tabular-nums dark:bg-white/10 dark:text-slate-400"
                >
                  {codes.length}
                </span>
              )}
            </Link>
          ))}
        <div className="mt-2 space-y-0.5 border-t border-slate-100 pt-2 dark:border-white/5">
          <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">
            Quick Shortcuts
          </p>
          {[
            { href: "/docs", label: "Documentation", icon: BookOpen },
            { href: "/pricing", label: "Free plan limits", icon: Info },
            ...visiblePages.filter((p) =>
              ["/health", "/flagged", "/app/admin/flags"].includes(p.href),
            ),
          ].map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              prefetch={false}
              href={["/docs", "/pricing"].includes(href) ? href : pathFor(href)}
              onClick={close}
              aria-current={pathname === pathFor(href) ? "page" : undefined}
              className="flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-100 aria-[current=page]:text-primary dark:text-slate-400 dark:hover:bg-white/5"
            >
              <Icon
                className={
                  href === "/health" ? "text-emerald-600" : "text-blue-500"
                }
                size={14}
              />
              {label}
            </Link>
          ))}
        </div>
        {!demo && shared?.identity?.platform_admin === true && (
          <div
            role="group"
            aria-label="Platform administration"
            className="mt-2 space-y-1 border-t pt-2"
          >
            <p className="px-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              Platform administration
            </p>
            {adminPreviews.map(({ href, label, icon: Icon }) => (
              <Link
                key={href}
                href={href}
                onClick={close}
                prefetch={false}
                aria-current={pathname === href ? "page" : undefined}
                className="flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium hover:bg-muted aria-[current=page]:bg-blue-50 aria-[current=page]:text-primary dark:aria-[current=page]:bg-blue-950/40"
              >
                <Icon size={16} />
                {label}
                <span className="ml-auto rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                  Soon
                </span>
              </Link>
            ))}
          </div>
        )}
      </nav>
      <div className="border-t border-slate-100 bg-slate-50/50 p-3 space-y-3 dark:border-white/5 dark:bg-black/20">
        <SidebarUsage />
        <div className="flex items-center justify-between gap-2 pt-1 text-xs">
          {demo ? (
            <Link href="/login" onClick={close}>
              Sign in
            </Link>
          ) : (
            <ShellAccountMenu close={close} />
          )}
          <ConsoleTheme compact />
        </div>
      </div>
    </aside>
  );
  return (
    <UsageContext.Provider value={usage}>
    <LinkActions.Provider value={{ create, openUtm: () => openForm(true), setCodes, workspaceName, plan }}>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-100 focus:bg-card focus:p-4"
      >
        Skip to content
      </a>
      <div
        data-app-shell={screen ? "screen" : "shell"}
        className={demo ? undefined : "flex items-start"}
      >
        {desktop && sidebar}
        <div className={demo ? "min-h-screen min-w-0 flex-1 lg:pl-64" : "flex min-h-screen min-w-0 flex-1 flex-col lg:pl-64"}>
          <header
            {...scope}
            className={
              font +
              " sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b border-slate-200 bg-white/95! px-4 backdrop-blur-md sm:px-6 dark:border-white/10 dark:bg-[#07080c]/95!"
            }
          >
            <div className="flex min-w-0 items-center gap-3">
              {!desktop && (
                <Drawer.Root open={menu} onOpenChange={setMenu}>
                  <Drawer.Trigger
                    className="grid size-[38px] shrink-0 place-items-center rounded-lg border border-slate-200 text-slate-700 transition-colors hover:bg-slate-100 lg:hidden dark:border-white/10 dark:text-slate-300 dark:hover:bg-white/5"
                    aria-label="Open navigation menu"
                  >
                    <Menu size={16} />
                  </Drawer.Trigger>
                  <Drawer.Portal>
                    <Drawer.Overlay
                      className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs"
                      data-console-backdrop=""
                    />
                    <Drawer.Content asChild aria-describedby={undefined}>
                      {sidebar}
                    </Drawer.Content>
                  </Drawer.Portal>
                </Drawer.Root>
              )}
              <nav
                aria-label="Breadcrumb"
                className="flex min-w-0 items-center gap-1.5 text-xs text-slate-500"
              >
                <Link
                  prefetch={false}
                  href={pathFor("/links")}
                  className="truncate font-medium text-slate-700 hover:text-blue-600 dark:text-slate-300"
                >
                  {workspaceName}
                </Link>
                <span className="select-none text-slate-400">/</span>
                <span className="truncate font-semibold text-slate-900 dark:text-slate-100">
                  {section}
                </span>
              </nav>
            </div>
            <div className="flex shrink-0 items-center gap-2.5">
              <Dialog open={command} onOpenChange={setCommand}>
                <DialogTrigger asChild>
                  <button
                    className="hidden items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-600 transition-colors hover:text-slate-800 md:flex dark:border-white/10 dark:bg-white/[0.03] dark:text-slate-400 dark:hover:text-slate-200"
                    aria-label="Open command palette"
                  >
                    <Search size={14} />
                    <span>Quick search…</span>
                    <kbd className="rounded border border-slate-200 bg-white px-1.5 py-0.5 font-mono text-[10px] dark:border-white/10 dark:bg-white/5">
                      ⌘K
                    </kbd>
                  </button>
                </DialogTrigger>
                <DialogContent
                  {...scope}
                  className={`${font} p-0 pt-5 sm:max-w-lg motion-reduce:animate-none`}
                >
                  <DialogTitle className="px-4">Go to page</DialogTitle>
                  <DialogDescription className="sr-only">
                    Search pages. Use arrow keys and Enter to navigate.
                  </DialogDescription>
                  <Command label="Search commands">
                    <CommandInput
                      aria-label="Search commands"
                      placeholder="Search pages…"
                    />
                    <CommandList>
                      <CommandEmpty>No matching pages.</CommandEmpty>
                      <CommandGroup heading="Workspace">
                        {[
                          ...(canCreate
                            ? [
                                {
                                  href: "/dashboard",
                                  label: "Create link",
                                  icon: Plus,
                                },
                              ]
                            : []),
                          ...visiblePages,
                          ...codes.map((code) => ({
                            href: "/links/" + encodeURIComponent(code),
                            label: "Open " + code,
                            icon: Link2,
                          })),
                          {
                            href: "/pricing",
                            label: "Free plan limits",
                            icon: Info,
                          },
                        ].map(({ href, label, icon: Icon }) => (
                          <CommandItem
                            key={label}
                            onSelect={() => {
                              setCommand(false);
                              if (label === "Create link") {
                                create();
                                return;
                              }
                              router.push(
                                ["/account", "/pricing"].includes(href)
                                  ? href
                                  : pathFor(href),
                              );
                            }}
                          >
                            <Icon size={16} aria-hidden />
                            {label}
                          </CommandItem>
                        ))}
                      </CommandGroup>
                    </CommandList>
                  </Command>
                </DialogContent>
              </Dialog>
              <ConsoleTheme />
            </div>
          </header>
          {demo && (
            <aside
              aria-label="Demo mode"
              className="border-b bg-accent px-4 py-3 text-center text-xs leading-relaxed text-accent-foreground"
            >
              Demo mode: sample data, nothing is sent to a server. Run it
              yourself with make demo.
            </aside>
          )}
          <div
            key={generation}
            id="main-content"
            tabIndex={-1}
            data-demo={demo || undefined}
            className={demo ? undefined : "flex-1 p-4 sm:p-6 lg:p-8 w-full max-w-7xl mx-auto"}
          >
            {children}
          </div>
        </div>
      </div>
      {canCreate &&
        [pathFor("/dashboard"), pathFor("/links")].includes(pathname) && (
          <Dialog open={creating} onOpenChange={setCreating}>
            <DialogContent
              onCloseAutoFocus={(event) => {
                event.preventDefault();
                const target = trigger.current?.isConnected
                  ? trigger.current
                  : document.querySelector<HTMLElement>(
                      'main [data-create-link]',
                    );
                target?.focus();
              }}
              data-design="v2"
              className={
                designFont.variable +
                " max-h-[90dvh] overflow-y-auto sm:max-w-xl"
              }
            >
              <DialogTitle className="text-lg font-bold tracking-tight">{utmMode ? "UTM Builder" : "Create New Short Link"}</DialogTitle>
              <DialogDescription>
                {demo
                  ? "Sample · Changes stay in this tab."
                  : "Choose a destination and optional link settings."}
              </DialogDescription>
              <ShortenForm modal utmMode={utmMode} cancel={() => setCreating(false)} />
            </DialogContent>
          </Dialog>
        )}
    </LinkActions.Provider>
    </UsageContext.Provider>
  );
}
