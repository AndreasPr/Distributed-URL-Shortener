"use client";
import { serviceSnapshot, subscribeService } from "../lib/reliability";
import { PlanLimitHint } from "./PlanLimitHint";

import { buildUTM, type UTMValues } from "../lib/utm";
import { passwordError } from "../lib/link-password";
import { PasswordField } from "./PasswordField";
import { UTMFields } from "./UTMFields";
import { useDemoMode } from "../lib/auth/demo-route";
import React, { useState, useSyncExternalStore } from "react";
import { shortLink } from "../lib/short-link";
import { apiClient } from "../lib/api";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { Sparkles, SlidersHorizontal } from "lucide-react";
import { Button } from "./ui/button";
import { Input } from "./ui/input";

export default function ShortenForm({
  quick = false,
  modal = false,
  utmMode = false,
  cancel,
}: {
  quick?: boolean;
  modal?: boolean;
  utmMode?: boolean;
  cancel?: () => void;
} = {}) {
  const [advanced, setAdvanced] = useState(utmMode);
  const errorId = quick ? "dashboard-quick-error" : "shorten-error";
  const fieldId = quick ? "dashboard-quick-url" : "long-url";
  const demo = useDemoMode();
  const shared = useWorkspaceIdentity();
  const controls = useSyncExternalStore(
    subscribeService,
    serviceSnapshot,
    serviceSnapshot,
  ).controls;
  const creationOff =
    !demo &&
    (controls?.read_only_mode === true ||
      controls?.link_creation_enabled === false);
  const passwordOff = !demo && controls?.password_links_enabled === false;
  const [url, setUrl] = useState("");
  const [password, setPassword] = useState("");
  const [utm, setUtm] = useState<UTMValues>({});
  const [replace, setReplace] = useState(false);
  const hasUTM = Object.values(utm).some(Boolean);
  let preview = url,
    utmError = "",
    kept: string[] = [];
  if (hasUTM) {
    try {
      const result = buildUTM(url, utm, replace);
      preview = result.url;
      kept = result.kept;
    } catch (error) {
      utmError = error instanceof Error ? error.message : "Invalid UTM values.";
    }
  }
  const [copied, setCopied] = useState(false);
  const [alias, setAlias] = useState("");
  const [expiry, setExpiry] = useState("");
  const [short, setShort] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (creationOff) {
      setError(
        "Changes are temporarily paused. Existing links remain available.",
      );
      return;
    }
    if (passwordOff && password) {
      setError("Setting or changing link passwords is temporarily disabled.");
      return;
    }
    if (
      expiry &&
      (!Number.isFinite(Date.parse(expiry)) || Date.parse(expiry) <= Date.now())
    ) {
      setError("Expiry must be in the future.");
      return;
    }
    if (password && passwordError(password)) {
      setError(passwordError(password));
      return;
    }
    if (utmError) {
      setError(utmError);
      return;
    }
    setLoading(true);
    setError(null);
    setShort(null);
    setCopied(false);
    try {
      const result = await apiClient.shorten(
        preview,
        alias || undefined,
        expiry ? new Date(expiry).toISOString() : undefined,
        password || undefined,
      );
      setShort(result.short_code);
      window.dispatchEvent(new CustomEvent("onboarding", { detail: "create" }));
      window.dispatchEvent(new Event("links-changed"));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "We couldn’t create the link. Check the destination and try again.",
      );
    } finally {
      setPassword("");
      setLoading(false);
    }
  };

  if (!demo && !shared?.identity)
    return <p role="status">Checking workspace permissions…</p>;
  if (!demo && shared?.identity?.role === "viewer")
    return (
      <p role="status">
        This workspace is read-only for viewers. You can view links and
        analytics.
      </p>
    );
  return (
    <form
      id={quick ? "quick-create" : "create-link"}
      onSubmit={submit}
      className={quick ? "space-y-2 pt-2" : "space-y-4"}
    >
      <div className={quick ? "flex flex-col gap-2 sm:flex-row" : "space-y-4"}>
        <div className="min-w-0 flex-1">
          <label
            htmlFor={fieldId}
            className={
              quick
                ? "sr-only"
                : "block text-sm font-medium text-foreground mb-2"
            }
          >
            {quick
              ? "Quick destination URL"
              : modal
                ? "Destination Target URL"
                : "Long URL"}
          </label>
          <Input
            id={fieldId}
            type="url"
            className={
              quick
                ? "w-full h-10 px-3.5 rounded-lg border-slate-300 bg-slate-50 text-xs dark:border-white/10 dark:bg-black/30"
                : undefined
            }
            maxLength={2048}
            aria-describedby={error ? errorId : undefined}
            onInvalid={(event) => {
              event.preventDefault();
              setError("Enter a valid URL, at most 2048 characters.");
            }}
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder={
              quick
                ? "Paste destination URL to instantly shorten"
                : "https://example.com/very/long/url"
            }
            required
          />
          {modal && (
            <p className="text-xs text-muted-foreground mt-1">
              Where visitors will be redirected
            </p>
          )}
        </div>
        {quick && (
          <Button type="submit" disabled={loading || creationOff}>
            <Sparkles aria-hidden size={14} />
            {loading ? "Shortening…" : "Quick Shorten"}
          </Button>
        )}
      </div>
      {!quick && (
        <>
          <div className={modal ? "grid sm:grid-cols-2 gap-3" : undefined}>
            {modal && (
              <div className="text-sm font-medium">
                Routing Domain
                <p className="mt-2 rounded-lg border bg-muted px-3 py-3 text-xs break-all">
                  {demo
                    ? "Sample only"
                    : shortLink("").replace(/\/$/, "") || "Default domain"}
                </p>
              </div>
            )}
            <div>
              <div
                className={
                  modal ? "flex items-center justify-between gap-2" : undefined
                }
              >
                <label
                  htmlFor="custom-alias"
                  className="block text-sm font-medium mb-2"
                >
                  {modal ? "Custom Slug (Optional)" : "Custom alias (optional)"}
                </label>
                {modal && (
                  <button
                    type="button"
                    className="flex min-h-11 items-center gap-1 text-xs text-primary hover:underline"
                    onClick={() => setAlias(crypto.randomUUID().slice(0, 8))}
                  >
                    <Sparkles aria-hidden size={12} />
                    Random
                  </button>
                )}
              </div>
              <Input
                id="custom-alias"
                value={alias}
                onChange={(e) => setAlias(e.target.value)}
                aria-describedby={error ? errorId : undefined}
                onInvalid={(event) => {
                  event.preventDefault();
                  setError(
                    "Alias must contain 3–32 letters, digits, hyphens or underscores.",
                  );
                }}
                minLength={3}
                maxLength={32}
                pattern={"[A-Za-z0-9_\\-]+"}
                placeholder={modal ? "my-custom-slug" : "my-link"}
              />
            </div>
          </div>
          {modal && (
            <button
              type="button"
              className="flex min-h-11 items-center gap-2 text-xs font-medium text-muted-foreground hover:text-primary"
              aria-controls="advanced-link-options"
              aria-expanded={advanced}
              onClick={() => setAdvanced(!advanced)}
            >
              <SlidersHorizontal size={14} aria-hidden />
              {advanced
                ? "Hide Advanced Options"
                : "Show Advanced Options (UTM, Expiration, Password)"}
            </button>
          )}
          <div
            id="advanced-link-options"
            hidden={modal && !advanced}
            className={
              modal
                ? "space-y-3 p-4 rounded-lg border bg-slate-50/70 dark:bg-white/[0.02]"
                : "space-y-4"
            }
          >
            {modal && (
              <h3 className="text-xs font-semibold">
                Attribution &amp; Security Rules
              </h3>
            )}
            {modal && (
              <UTMFields
                expanded={modal}
                values={utm}
                onChange={setUtm}
                replace={replace}
                onReplace={setReplace}
              />
            )}
            <div>
              <label
                htmlFor="expires-at"
                className="block text-sm font-medium mb-2"
              >
                Expires at (optional, your local time)
              </label>
              <Input
                id="expires-at"
                type="datetime-local"
                value={expiry}
                onChange={(e) => setExpiry(e.target.value)}
              />
            </div>
            {demo ? (
              <p className="text-sm text-muted-foreground">
                Password protection needs a real workspace.
              </p>
            ) : passwordOff ? (
              <p role="status">
                Setting or changing link passwords is temporarily disabled.
                Removal and unlock still work.
              </p>
            ) : (
              <details>
                <summary className="cursor-pointer py-2">
                  Password protect this link
                </summary>
                <PasswordField
                  value={password}
                  onChange={setPassword}
                  label="Link password (optional)"
                  newPassword
                />
                <p className="text-sm">
                  Use 6–128 characters. Anyone with the password can open the
                  link.
                </p>
              </details>
            )}
            {!modal && (
              <UTMFields
                expanded={modal}
                values={utm}
                onChange={setUtm}
                replace={replace}
                onReplace={setReplace}
              />
            )}
          </div>
          {hasUTM && (
            <div>
              <label>
                Final URL preview
                <Input readOnly value={preview} />
              </label>
              <p>{preview.length}/2048 characters</p>
              {kept.length > 0 && (
                <p>
                  Keeping existing values: {kept.join(", ")}. Select Replace to
                  change them.
                </p>
              )}
              {utmError && <p role="alert">{utmError}</p>}
            </div>
          )}
          <div
            className={
              modal
                ? "flex flex-wrap justify-end gap-2 border-t pt-4"
                : undefined
            }
          >
            {modal && (
              <Button type="button" variant="outline" onClick={cancel}>
                Cancel
              </Button>
            )}
            <Button type="submit" disabled={loading || creationOff}>
              {loading
                ? "Shortening…"
                : modal
                  ? "Create Short Link"
                  : "Shorten"}
            </Button>
          </div>
        </>
      )}
      {creationOff && (
        <p role="status">
          Changes are temporarily paused. Existing links remain available.
        </p>
      )}
      {error && (
        <div
          id={errorId}
          role="alert"
          className="p-3 bg-muted border border-destructive rounded text-destructive text-sm"
        >
          {error}
          <PlanLimitHint message={error} />
        </div>
      )}

      {short && (
        <div className="p-4 bg-accent border border-border rounded">
          <div className="text-sm font-medium text-accent-foreground mb-2">
            {demo
              ? "Created in this tab only. This is not a working redirect link."
              : "Success!"}
          </div>
          <div className="text-sm text-accent-foreground mb-2">
            {demo ? "Short code:" : "Short link:"}
          </div>
          <div className="text-lg font-mono font-semibold text-accent-foreground break-all">
            {demo ? short : shortLink(short)}
          </div>
          <button
            type="button"
            className="border rounded px-3 py-2 mt-3"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(
                  demo ? short : shortLink(short),
                );
                setCopied(true);
                window.dispatchEvent(
                  new CustomEvent("onboarding", { detail: "copy" }),
                );
              } catch {
                setError(
                  "Copy unavailable; select the code to copy it manually.",
                );
              }
            }}
          >
            {copied ? "Copied!" : demo ? "Copy code" : "Copy short link"}
          </button>
        </div>
      )}
    </form>
  );
}
