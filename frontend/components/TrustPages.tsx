"use client";
import { ShieldAlert } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Button } from "./ui/button";
import { Turnstile } from "./Turnstile";
import { Input } from "./ui/input";
import { designFont } from "../lib/design-font";

const base = process.env.NEXT_PUBLIC_API_URL || "";
const reasons: Record<string, string> = {
  public_report: "Someone reported this link for review.",
  homoglyph: "The host contains characters resembling other letters.",
  punycode: "The host uses an internationalized domain name.",
  mixed_script: "The host mixes writing systems.",
  brand_subdomain: "A subdomain resembles a brand name.",
  credential_path: "The path uses account or password-related words.",
  suspicious_tld: "The domain ending is on the project's caution list.",
  deep_subdomains: "The host has unusually many subdomains.",
  random_label: "Part of the host looks randomly generated.",
  base64_query: "The query contains a long encoded value.",
  shortener_chain: "The destination appears to be another shortener.",
  ip_literal: "The destination uses an IP address instead of a domain name.",
  long_url: "The destination URL is unusually long.",
  many_digits: "The destination contains many digits.",
  many_specials: "The destination contains many special characters.",
};
class PublicError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}
function warningError(cause: unknown): string {
  if (cause instanceof PublicError && cause.status === 451) return "This link is blocked. You cannot continue.";
  if (cause instanceof PublicError && cause.status === 410) return "This link has expired. You cannot continue.";
  return "This link is unavailable. Please go back or report the link.";
}
async function publicRequest(path: string, body?: unknown) {
  const response = await fetch(base + path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "omit",
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
  });
  if (!response.ok) {
    if (response.status === 429) throw new PublicError(`Too many requests. Retry after ${response.headers.get("Retry-After") || "60"} seconds.`, response.status);
    if (response.status === 451) throw new PublicError("This link is blocked. You cannot continue.", response.status);
    if (response.status === 404 || response.status === 410) throw new PublicError("This link is unavailable or expired.", response.status);
    throw new PublicError("Unable to complete this request. Please retry the security check.", response.status);
  }
  return response.json();
}
export function WarningPage({ code }: { code: string }) {
  const [data, setData] = useState<{host: string; reasons: string[]} | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    publicRequest(`/warnings/${encodeURIComponent(code)}`).then(value => { if (active) setData(value); }).catch(cause => { if (active) setError(warningError(cause)); });
    return () => { active = false; };
  }, [code]);
  async function proceed() {
    setBusy(true);
    try {
      const result = await publicRequest(`/warnings/${encodeURIComponent(code)}/continue`, {});
      const destination = new URL(result.redirect_url);
      if (!["https:", "http:"].includes(destination.protocol) || destination.username || destination.password) throw new Error("Invalid destination");
      window.location.assign(destination.href);
    } catch (cause) {
      setError(warningError(cause));
      setBusy(false);
    }
  }
  return <div className={`${designFont.variable} w-full mx-auto max-w-md text-sm text-center space-y-5 px-4 py-12`}>
    <ShieldAlert className="mx-auto size-14 rounded-2xl p-3 bg-rose-500/10 text-rose-700 dark:text-rose-300"/><h1 className="text-center text-3xl font-extrabold tracking-tight">Review this destination</h1>
    <p>This link is suspicious and may be unsafe. A warning is no guarantee that the destination is safe.</p>
    {error && <p role="alert">{error}</p>}
    {data && <><p>Destination host: <code className="mt-2 block break-all rounded-lg border bg-muted p-4">{data.host}</code></p>
      <ul className="list-disc pl-6">{data.reasons.map(reason => <li key={reason}>{reasons[reason] || "Automated checks could not establish confidence in this destination."}</li>)}</ul>
      <Button className="min-h-11" disabled={busy || !!error} onClick={proceed}>Continue</Button></>}
    <Link href="/" className="ml-4 inline-flex min-h-11 items-center underline">Go back</Link>
    <p><Link href={`/report/${encodeURIComponent(code)}`} className="underline">Report this link</Link></p>
  </div>;
}
export function ReportPage({ code, nonce }: { code: string; nonce: string }) {
  const [token, setToken] = useState("");
  const onToken = useCallback((value: string) => setToken(value), []);
  const [category, setCategory] = useState("phishing");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [widget, setWidget] = useState(0);
  return <div className={`${designFont.variable} w-full mx-auto max-w-3xl space-y-8 px-4 sm:px-6 py-12`}><h1 className="text-center text-3xl font-extrabold tracking-tight">Report a link</h1>
    <p className="text-xs sm:text-sm break-all">Reporting short code: <code>{code}</code></p>
    <p className="rounded-xl border bg-muted p-4 text-sm">No account is required. Do not submit passwords or personal information.</p>
    <form className="space-y-4 panel p-5" onSubmit={async event => {
      event.preventDefault(); setBusy(true); setMessage("");
      try { await publicRequest("/reports", { short_code: code, category, captcha_token: token }); setMessage("Report received. It is queued for review."); }
      catch (cause) { setMessage(cause instanceof Error ? cause.message : "Report failed"); }
      finally { setBusy(false); setToken(""); setWidget(value => value + 1); }
    }}>
      <h2 className="text-lg font-bold">Report details</h2><label className="block">Reason<select aria-describedby="category-help" className="ml-3 min-h-11 rounded border bg-background p-2" value={category} onChange={event => setCategory(event.target.value)}>
        <option value="phishing">Phishing</option><option value="malware">Malware</option><option value="spam">Spam</option><option value="other">Other abuse</option>
      </select></label>
      <ul id="category-help" className="space-y-2 text-sm text-muted-foreground">
        <li>Phishing: attempts to steal credentials or impersonate a trusted service.</li>
        <li>Malware: harmful downloads or software.</li>
        <li>Spam: unsolicited or repetitive content.</li>
        <li>Other abuse: a concern that does not fit the categories above.</li>
      </ul>
      <Turnstile key={widget} nonce={nonce} onToken={onToken} action="report" />
      <Button className="min-h-11" type="submit" disabled={!token || busy}>Submit report</Button>
    </form><p role="status">{message}</p><Link className="underline" href="/abuse">Abuse contact and policy</Link>
  </div>;
}

export function ReportEntry() {
  const router = useRouter();
  const [code, setCode] = useState("");
  return <form className="flex flex-wrap items-end gap-3" onSubmit={event => {
    event.preventDefault();
    if (/^[A-Za-z0-9_-]{1,32}$/.test(code)) router.push(`/report/${encodeURIComponent(code)}`);
  }}><label className="min-w-0 flex-1 space-y-2">Short code <Input className="min-h-11" required pattern="[A-Za-z0-9_-]{1,32}" maxLength={32} value={code} onChange={event => setCode(event.target.value)} /></label><Button className="min-h-11" type="submit">Report a link</Button></form>;
}
