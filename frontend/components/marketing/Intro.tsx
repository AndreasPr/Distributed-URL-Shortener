import { contentFor } from "../../lib/content/public-pages";
import {
  Globe,
  Shield,
  Terminal,
  Heart,
  Lock,
  KeyRound,
  FileText,
  ShieldCheck,
  AlertCircle,
  CheckCircle,
} from "lucide-react";
import { Label } from "./Parts";
export function Intro({
  path,
  label,
  wide = false,
  children,
}: {
  path: string;
  label: string;
  wide?: boolean;
  children?: React.ReactNode;
}) {
  const { title, lead } = contentFor(path);
  return (
    <div
      className={
        wide
          ? "text-center max-w-3xl mx-auto space-y-4"
          : path === "/about"
            ? "space-y-3"
            : path === "/contact"
              ? "text-center max-w-xl mx-auto space-y-2"
              : "text-center max-w-xl mx-auto space-y-3"
      }
    >
      {path === "/qr-codes" && <Label>{label}</Label>}
      <h1
        className={
          "text-3xl font-extrabold tracking-tight " +
          (wide ? "sm:text-5xl" : path === "/contact" ? "" : "sm:text-4xl")
        }
      >
        {title}
      </h1>
      <p
        className={
          (wide
            ? "text-sm sm:text-base"
            : path === "/about"
              ? "text-sm"
              : "text-xs sm:text-sm") + " leading-relaxed text-muted-foreground"
        }
      >
        {lead.text}
      </p>
      {children}
    </div>
  );
}
export function Cards({ entries }: { entries: [string, string][] }) {
  return (
    <div className="grid sm:grid-cols-2 gap-4">
      {entries.map(([title, body], i) => {
        const Icon = (
          entries.length === 4
            ? [Globe, Shield, Terminal, Heart]
            : [Lock, KeyRound, ShieldCheck, AlertCircle, FileText, CheckCircle]
        )[i];
        return (
          <div
            className={
              entries.length === 4
                ? "panel p-4 space-y-2"
                : "panel p-5 space-y-2"
            }
            key={title}
          >
            <div className="flex items-center gap-2">
              <Icon
                aria-hidden
                className="size-4 shrink-0 text-emerald-600 dark:text-emerald-400"
              />
              <h3 className="text-sm font-semibold">{title}</h3>
            </div>
            <p className="pl-6 text-xs leading-relaxed text-muted-foreground">
              {body}
            </p>
          </div>
        );
      })}
    </div>
  );
}
