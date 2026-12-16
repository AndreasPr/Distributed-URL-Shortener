"use client";

import { brand, qrInk } from "./Brand";
import { Copy, Download } from "lucide-react";
import Link from "next/link";
import { useRef, useState, useSyncExternalStore, type FormEvent } from "react";
import { apiClient, APIError, type AnonymousResult } from "../lib/api";
import {
  anonymousMessage,
  serviceSnapshot,
  showAnonymous,
  subscribeService,
} from "../lib/reliability";
import { shortLink } from "../lib/short-link";
import { Turnstile } from "./Turnstile";
import { Button } from "./ui/button";
import { Input } from "./ui/input";

export default function QuickShorten({
  nonce,
  sample = false,
}: {
  nonce: string;
  sample?: boolean;
}) {
  const { controls } = useSyncExternalStore(
    subscribeService,
    serviceSnapshot,
    serviceSnapshot,
  );
  if (!sample && !showAnonymous(controls)) return null;
  return <QuickForm nonce={nonce} sample={sample} />;
}

function QuickForm({ nonce, sample }: { nonce: string; sample: boolean }) {
  const [token, setToken] = useState("");
  const [widget, setWidget] = useState(0);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [result, setResult] = useState<AnonymousResult | null>(null);
  const feedback = useRef<HTMLParagraphElement>(null);
  const url =
    result && (sample ? result.short_url : shortLink(result.short_code));
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || (!sample && !token)) return;
    const form = event.currentTarget;
    const value = String(new FormData(form).get("destination") || "");
    setBusy(true);
    setMessage("Creating quick link…");
    try {
      setResult(await apiClient.anonymousShorten(value, token));
      form.reset();
      setMessage(
        sample
          ? "Sample only. This link does not redirect."
          : "Quick link created.",
      );
    } catch (error) {
      setMessage(
        error instanceof APIError ? error.message : anonymousMessage(0, null),
      );
      setWidget((n) => n + 1);
    } finally {
      setToken("");
      setBusy(false);
      feedback.current?.focus();
    }
  }
  async function download() {
    if (!url || !result) return;
    try {
      const { buildMatrix, drawPng, qrFilename } = await import(
        "../lib/qr-code"
      );
      const canvas = document.createElement("canvas");
      drawPng(canvas, buildMatrix(url), 512, qrInk.Black, brand.white);
      const a = document.createElement("a");
      a.download = qrFilename(result.short_code, "png");
      a.href = canvas.toDataURL("image/png");
      a.click();
    } catch {
      setMessage("Could not generate a QR code. Copy the link instead.");
    }
  }
  async function copy() {
    if (!url) return;
    try {
      await navigator.clipboard.writeText(url);
      setMessage("Quick link copied.");
    } catch {
      setMessage("Copy unavailable. Select the link to copy it.");
    }
  }
  return (
    <section
      data-design="v2"
      aria-labelledby="quick-title"
      className={
        sample
          ? "my-8 space-y-4 rounded-xl border bg-card p-3 sm:p-6"
          : "mt-8 max-w-2xl mx-auto rounded-2xl border bg-card p-3 sm:p-4 shadow-lg text-left space-y-3 text-xs"
      }
    >
      <h2
        id="quick-title"
        className={sample ? "text-2xl font-semibold" : "sr-only"}
      >
        {sample ? "Sample quick link" : "Create a quick link"}
      </h2>
      <p>
        Expires in 7 days. No statistics or editing. Anyone with the link can
        open it.
      </p>
      {!result && (
        <form
          onSubmit={submit}
          className={
            sample ? "space-y-4" : "grid sm:grid-cols-[1fr_auto] gap-2"
          }
        >
          <label className={sample ? "" : "sr-only"} htmlFor="quick-url">
            Destination URL
          </label>
          <Input
            id="quick-url"
            name="destination"
            type="url"
            autoComplete="off"
            required
            maxLength={2048}
            className={sample ? "min-h-11" : "h-12 px-4 text-sm"}
            placeholder={
              sample
                ? "https://example.org"
                : "Paste a long link here to shorten"
            }
          />
          <Button
            className={
              sample ? "min-h-11" : "h-12 px-6 text-sm bg-brand text-paper"
            }
            disabled={busy || (!sample && !token)}
          >
            {sample ? "Try sample" : "Create quick link"}
          </Button>
          {!sample && (
            <div className="sm:col-span-2">
              <Turnstile
                key={widget}
                nonce={nonce}
                onToken={setToken}
                action="anonymous_shorten"
              />
            </div>
          )}
        </form>
      )}
      <p tabIndex={-1} ref={feedback} role="status" aria-live="polite">
        {message}
      </p>
      {result && url && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl border border-primary bg-accent dark:bg-accent/20">
            {sample ? (
              <p className="break-all select-all">{url}</p>
            ) : (
              <div>
                <strong>Short link ready</strong>
                <a
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block text-base font-mono font-bold break-all hover:underline"
                >
                  {url}
                </a>
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                aria-label="Copy quick link"
                className="min-h-11"
                variant="outline"
                onClick={copy}
              >
                <Copy aria-hidden />
                Copy
              </Button>
              {!sample && (
                <Button type="button" onClick={download}>
                  <Download aria-hidden />
                  Download QR
                </Button>
              )}
            </div>
          </div>
          <p>
            Expires{" "}
            <time dateTime={result.expires_at}>
              {new Date(result.expires_at).toLocaleString()}
            </time>
          </p>
          <Link
            href="/signup"
            prefetch={false}
            className="inline-flex min-h-11 items-center underline"
          >
            Create a free account to keep and track this link
          </Link>
          <p>
            You must create it again in your account. This temporary link cannot
            be transferred.
          </p>
        </div>
      )}
    </section>
  );
}
