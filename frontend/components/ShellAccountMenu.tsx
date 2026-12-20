"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { UserRound, Sun, Moon } from "lucide-react";
import { useTheme } from "next-themes";
import { toast } from "sonner";
import { browserAuth, signOut } from "../lib/auth/browser";
import { displayName } from "../lib/auth/display-name";
import { designFont } from "../lib/design-font";
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
} from "./ui/dropdown-menu";
import { SessionLink } from "./SessionLink";

export function ConsoleTheme({ compact = false }: { compact?: boolean }) {
  const { resolvedTheme, setTheme } = useTheme();
  return (
    <button
      type="button"
      aria-label={compact ? "Switch sidebar theme" : "Toggle color theme"}
      onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
      className={
        "grid shrink-0 place-items-center rounded-lg border border-slate-200 text-slate-700 transition-colors hover:bg-slate-100 dark:border-white/10 dark:hover:bg-white/5 " +
        (compact ? "size-7 [&_svg]:size-3.5" : "size-[38px] [&_svg]:size-4")
      }
    >
      <Moon className="dark:hidden" />
      <Sun className="hidden text-amber-400 dark:block" />
    </button>
  );
}
export function ShellAccountMenu({ close }: { close: () => void }) {
  const router = useRouter();
  const local = process.env.NEXT_PUBLIC_LOCAL_AUTH === "true";
  const [profile, setProfile] = useState({ name: "", email: "" });
  useEffect(() => {
    if (
      local ||
      !process.env.NEXT_PUBLIC_SUPABASE_URL ||
      !process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
    )
      return;
    const { data } = browserAuth().auth.onAuthStateChange((_, session) => {
      setProfile({
        name: displayName(session?.user.user_metadata),
        email: session?.user.email ?? "",
      });
    });
    return () => data.subscription.unsubscribe();
  }, [local]);
  if (local) return <SessionLink />;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button
          aria-label="Account menu"
          className="flex min-w-0 items-center gap-2 rounded-lg text-left"
        >
          <span className="grid size-7 shrink-0 place-items-center rounded-full border border-slate-300 bg-slate-100 text-slate-600 dark:border-white/20 dark:bg-white/10 dark:text-slate-300">
            <UserRound size={16} />
          </span>
          <span className="min-w-0">
            <span className="block truncate text-xs font-semibold text-slate-900 dark:text-slate-100">
              {profile.name || "My account"}
            </span>
            <span className="block truncate text-[10px] text-slate-600 dark:text-slate-400">
              {profile.email}
            </span>
          </span>
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        data-design="v2"
        className={
          designFont.variable +
          " border-slate-200 bg-white dark:border-white/10 dark:bg-[#0f111a] [&_[role=menuitem]]:text-xs"
        }
        align="start"
        side="top"
      >
        <DropdownMenuItem asChild>
          <Link href="/account" onClick={close}>
            Account
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link href="/settings" onClick={close}>
            Settings
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem
          onSelect={async () => {
            try {
              await signOut();
              close();
              router.replace("/login");
              router.refresh();
            } catch (error) {
              toast.error(
                error instanceof Error ? error.message : "Sign out failed",
              );
            }
          }}
        >
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
