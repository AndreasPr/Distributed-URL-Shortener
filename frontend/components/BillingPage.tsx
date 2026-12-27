"use client";
import { useEffect, useRef, useState } from "react";
import {
  Check,
  CreditCard,
  Download,
  ExternalLink,
  Sparkles,
} from "lucide-react";
import {
  realClient,
  type BillingSummary,
  type BillingInterval,
  type Tier,
  type InvoicePage,
} from "../lib/api";
import { designFont } from "../lib/design-font";
import { useDemoMode } from "../lib/auth/demo-route";
import { freeDefaults, meterPercent, planCatalog } from "../lib/entitlements";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { useConsoleUsage } from "./SidebarUsage";
import { SettingsNav } from "./SettingsNav";
import {
  Card,
  CardTitle,
  CardContent,
  CardHeader,
  CardDescription,
} from "./ui/card";
import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "./ui/table";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";

function stripeURL(value: string | null) {
  if (!value) return null;
  try {
    const url = new URL(value);
    if (
      url.protocol === "https:" &&
      !url.username &&
      !url.password &&
      (url.hostname === "stripe.com" || url.hostname.endsWith(".stripe.com"))
    )
      return url.href;
  } catch {
    return null;
  }
  return null;
}
const date = (value: string | number) =>
  new Date(value).toISOString().slice(0, 10);
const dollars = (amount: number) => "USD " + (amount / 100).toFixed(2);
const label = (name: string) => name.charAt(0).toUpperCase() + name.slice(1);
const sample: BillingSummary = {
  enabled: true,
  plan: "free",
  effective_plan: "free",
  plans: planCatalog.paid as BillingSummary["plans"],
};
const pending =
  "Your payment is being processed, this can take a minute; refresh this page.";

export default function BillingPage() {
  const demo = useDemoMode();
  const shared = useWorkspaceIdentity();
  const me = shared?.identity;
  return (
    <main data-design="v2" className={designFont.variable}>
      <div className="space-y-6">
        <SettingsNav />
        <h2 className="text-lg font-bold tracking-tight">
          Billing &amp; Invoices{demo && " — Sample"}
        </h2>
        {demo ? (
          <Subscription role="sample" />
        ) : !me ? (
          <p role="status">{shared?.error || "Checking permissions…"}</p>
        ) : me.role === "admin" || me.role === "owner" ? (
          <Subscription key={me.workspace_id + me.role} role={me.role} />
        ) : (
          <p>Billing is managed by workspace owners.</p>
        )}
      </div>
    </main>
  );
}

function Subscription({ role }: { role: string }) {
  const demo = role === "sample",
    owner = role === "owner";
  const { data, retry } = useConsoleUsage();
  const refreshed = useRef<string | null>(null);
  const [summary, setSummary] = useState<BillingSummary | null>(
    demo ? sample : null,
  );
  // Checkout may change access after the shell cached this workspace.
  useEffect(() => {
    if (
      !demo &&
      summary?.enabled &&
      data &&
      data.plan.id !== summary.effective_plan &&
      refreshed.current !== summary.effective_plan
    ) {
      refreshed.current = summary.effective_plan;
      retry();
    }
  }, [data, demo, retry, summary]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [activating, setActivating] = useState(false);
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [interval, setIntervalChoice] = useState<BillingInterval>("month");
  const [selected, setSelected] = useState("");
  const mounted = useRef(false);
  useEffect(() => {
    if (demo) return;
    mounted.current = true;
    let live = true,
      deadline: number,
      poll: number;
    function stop() {
      live = false;
      window.clearTimeout(deadline);
      window.clearTimeout(poll);
    }
    async function load() {
      const url = new URL(location.href);
      const checkout = url.searchParams.get("checkout");
      if (checkout) {
        url.searchParams.delete("checkout");
        history.replaceState(
          history.state,
          "",
          url.pathname + url.search + url.hash,
        );
      }
      setSelected(url.searchParams.get("plan") || "");
      if (url.searchParams.get("interval") === "year")
        setIntervalChoice("year");
      if (checkout === "cancel")
        setNotice(
          "Returned from Stripe. Review your current subscription below.",
        );
      const returning = owner && checkout === "success";
      if (returning) {
        setActivating(true);
        setNotice("Checking your payment");
        deadline = window.setTimeout(() => {
          stop();
          setNotice(pending);
        }, 30000);
      }
      async function request(sync: boolean) {
        try {
          const next = await (sync
            ? realClient.syncBilling()
            : realClient.getBillingSummary());
          if (!live) return;
          setSummary(next);
          if (!returning) {
            setActivating(false);
            return;
          }
          if (
            !next.enabled ||
            (next.status === "active" &&
              ["pro", "team"].includes(next.effective_plan))
          ) {
            window.clearTimeout(deadline);
            setActivating(false);
            setNotice(next.enabled ? "Your plan is now active" : "");
          } else poll = window.setTimeout(() => request(false), 2000);
        } catch (cause) {
          if (!live) return;
          window.clearTimeout(deadline);
          setNotice("");
          setError((cause as Error).message);
        }
      }
      await request(returning);
    }
    // Defer consumption of the one-time return until this mount survives effect replay.
    const initial = window.setTimeout(load, 0);
    return () => {
      mounted.current = false;
      window.clearTimeout(initial);
      stop();
    };
  }, [attempt, owner, demo]);
  async function navigate(plan?: Tier) {
    setBusy(true);
    setError("");
    try {
      const result = await (plan
        ? realClient.startCheckout(plan, interval)
        : realClient.openPortal());
      if (!mounted.current) return;
      const url = stripeURL(result.url);
      if (!url)
        throw new Error("Invalid Stripe destination. Navigation blocked.");
      location.assign(url);
    } catch (cause) {
      setBusy(false);
      setError((cause as Error).message);
    }
  }
  const messages = (
    <>
      {notice && <p role="status">{notice}</p>}
      {error && (
        <div role="alert">
          {error}{" "}
          <Button
            variant="outline"
            onClick={() => {
              setError("");
              setAttempt((n) => n + 1);
            }}
          >
            Reload billing
          </Button>
        </div>
      )}
    </>
  );
  if (!summary)
    return (
      <>
        {messages}
        {!error && !notice && <p role="status">Loading billing…</p>}
      </>
    );
  if (!summary.enabled)
    return (
      <>
        {messages}
        <p>Billing is not enabled on this deployment.</p>
      </>
    );
  const paid = summary.plan !== "free" || summary.status === "past_due";
  const portal = owner && summary.has_customer;
  const current = summary.plans
    ?.find((p) => p.id === summary.plan)
    ?.prices.find((p) => p.interval === summary.interval);
  const period = summary.current_period_end;
  const meters =
    data?.plan.id !== summary.effective_plan
      ? []
      : data.meters.filter(
          (m) => m.name === "workspace_links" || m.name === "members",
        );
  return (
    <div className="space-y-6 animate-in fade-in duration-150">
      {messages}
      {summary.checkout_paused && !demo && <p role="status">New subscriptions are temporarily unavailable</p>}
      {summary.mode === "test" && (
        <Badge variant="outline" className="whitespace-normal">
          Test mode: no real charges, use Stripe test cards
        </Badge>
      )}
      {!owner && !demo && <p>Only the workspace owner can change billing.</p>}
      {summary.status === "past_due" && (
        <p role="alert">
          Payment past due.{" "}
          {summary.grace_ends_at &&
            "Grace ends " + date(summary.grace_ends_at) + " UTC."}{" "}
          After grace the plan returns to Free. Existing data is kept. Only
          additions over Free limits are refused.
        </p>
      )}
      {summary.cancel_at_period_end && (
        <p>Subscription will end at the end of this billing period.</p>
      )}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Plan Overview Card */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <CardTitle className="text-base">
                  Current Subscription
                </CardTitle>

                <Badge variant="outline">
                  {label(
                    (summary.status || summary.effective_plan).replaceAll(
                      "_",
                      " ",
                    ),
                  )}
                </Badge>
              </div>
              <CardDescription>
                Current access: {label(summary.effective_plan)}
              </CardDescription>
            </div>
            {portal && (
              <Button
                variant="outline"
                size="sm"
                disabled={busy || activating}
                onClick={() => navigate()}
              >
                Manage in Stripe <ExternalLink className="w-3.5 h-3.5" />
              </Button>
            )}
          </CardHeader>

          <CardContent className="space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 p-4 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50/50 dark:bg-black/20">
              <div>
                <p className="text-2xl font-bold font-mono tracking-tight text-slate-900 dark:text-slate-100">
                  {label(summary.plan)} Plan
                </p>
                {summary.interval && (
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {summary.interval === "month" ? "Monthly" : "Yearly"}
                  </p>
                )}
              </div>
              <div className="text-right">
                {current && (
                  <>
                    <span className="text-3xl font-bold font-mono text-slate-900 dark:text-slate-100">
                      {dollars(current.amount)}
                    </span>
                    <span className="text-xs text-muted-foreground font-mono">
                      {" "}
                      / {current.interval}
                    </span>
                  </>
                )}
                {period && (
                  <p className="text-[11px] text-muted-foreground">
                    {summary.cancel_at_period_end ||
                    summary.status === "canceled"
                      ? "Period end"
                      : summary.status === "active"
                        ? "Renews on"
                        : "Period end"}{" "}
                    {date(period)} UTC
                  </p>
                )}
              </div>
            </div>

            {/* Dual Usage Meters */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-1">
              {meters?.map(
                (m) =>
                  m.used !== null && (
                    <div
                      key={m.name}
                      className="p-3.5 rounded-lg border border-slate-200 dark:border-white/10 space-y-2"
                    >
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold text-slate-700 dark:text-slate-300">
                          {m.name === "members" ? "Members" : "Links used"}
                        </span>
                        <span className="font-mono font-bold text-slate-900 dark:text-slate-100">
                          {Math.round(meterPercent(m.used, m.limit))}%
                        </span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-white/10 h-2 rounded-full overflow-hidden">
                        <div
                          className={
                            (m.name === "members"
                              ? "bg-emerald-600"
                              : "bg-blue-600") +
                            " h-full rounded-full transition-all"
                          }
                          style={{ width: meterPercent(m.used, m.limit) + "%" }}
                        />
                      </div>
                      <div className="flex items-center justify-between text-[11px] font-mono text-muted-foreground">
                        <span>{m.used}</span>
                        <span>/ {m.limit}</span>
                      </div>
                    </div>
                  ),
              )}
            </div>
          </CardContent>
        </Card>

        {/* Payment Method Card */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-1.5">
              <CreditCard className="w-4 h-4 text-slate-500" />
              <span>Payment Details</span>
            </CardTitle>

            <CardDescription>Managed securely by Stripe</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {portal && (
              <div className="pt-2">
                <Button
                  disabled={busy || activating}
                  variant="outline"
                  size="sm"
                  className="w-full justify-center h-auto min-h-11 whitespace-normal"
                  onClick={() => navigate()}
                >
                  Update payment method
                </Button>
              </div>
            )}
            {paid && portal && (
              <Button
                variant="outline"
                disabled={busy || activating}
                onClick={() => navigate()}
              >
                Cancel subscription
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      {/* 3. Change Plan Comparison Selector */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span>Change Workspace Tier</span>
          </CardTitle>
          <CardDescription>Prices in USD per billing interval.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2 mb-4 flex-wrap">
            {(["month", "year"] as const).map((i) => (
              <Button
                key={i}
                variant={interval === i ? "default" : "outline"}
                aria-pressed={interval === i}
                onClick={() => setIntervalChoice(i)}
              >
                {label(i)}
              </Button>
            ))}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[freeDefaults, ...(summary.plans ?? [])].map((plan) => {
              const isCurrent = plan.id === summary.effective_plan;
              const price =
                "prices" in plan
                  ? plan.prices.find((v) => v.interval === interval)
                  : null;
              return (
                <div
                  key={plan.id}
                  className={`p-5 rounded-xl border flex flex-col justify-between transition-all ${
                    isCurrent
                      ? "border-blue-600 bg-blue-50/20 dark:bg-blue-950/20 ring-1 ring-blue-600"
                      : "border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a] hover:border-slate-300"
                  }`}
                >
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between">
                      <h3 className="font-bold text-base text-slate-900 dark:text-slate-100">
                        {label(plan.id)}
                      </h3>
                      {isCurrent ? (
                        <Badge variant="outline">Current Plan</Badge>
                      ) : selected === plan.id ? (
                        <Badge variant="outline">Selected</Badge>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap items-baseline gap-1">
                      <span className="text-2xl font-bold font-mono text-slate-900 dark:text-slate-100 break-words">
                        {price
                          ? dollars(price.amount)
                          : plan.id === "free"
                            ? "Free"
                            : "Unavailable"}
                      </span>
                      {price && (
                        <span className="text-xs text-muted-foreground font-mono">
                          /{interval}
                        </span>
                      )}
                    </div>
                    <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-400 pt-2 border-t border-slate-100 dark:border-white/5">
                      {[
                        plan.daily + " daily links",
                        plan.total + " workspace links",
                        plan.members + " members",
                        plan.api_keys + " API keys",
                        plan.bio_pages + " bio page",
                        plan.bio_links + " links per page",
                        plan.bulk_enabled
                          ? plan.bulk_rows + " rows per import"
                          : "Bulk import off",
                        plan.password_enabled
                          ? "Password protection"
                          : "Password protection off",
                      ].map((f) => (
                        <li key={f} className="flex items-center gap-1.5">
                          <Check className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                          <span>{f}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="pt-5">
                    {owner && !isCurrent && !paid && price && (
                      <Button
                        className="w-full justify-center whitespace-normal h-auto min-h-11"
                        disabled={busy || activating || summary.checkout_paused}
                        onClick={() => navigate(plan.id as Tier)}
                      >
                        Upgrade to {label(plan.id)}
                      </Button>
                    )}
                    {portal &&
                      paid &&
                      plan.id !== summary.plan &&
                      plan.id !== "free" && (
                        <Button
                          className="w-full justify-center whitespace-normal h-auto min-h-11"
                          disabled={busy || activating}
                          onClick={() => navigate()}
                        >
                          Change plan
                        </Button>
                      )}
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {(owner || demo) && (
        <Invoices key={String(summary.has_customer)} demo={demo} />
      )}
    </div>
  );
}

function Invoices({ demo }: { demo: boolean }) {
  const [items, setItems] = useState<InvoicePage["items"]>([]);
  const [cursor, setCursor] = useState<string>();
  const [next, setNext] = useState<string | null>(null);
  const [retry, setRetry] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(!demo);
  useEffect(() => {
    if (demo) return;
    let live = true;
    realClient
      .listInvoices(12, cursor)
      .then((page) => {
        if (!live) return;
        setItems((old) => (cursor ? [...old, ...page.items] : page.items));
        setNext(page.has_more ? page.next_cursor : null);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, [demo, cursor, retry]);
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">
          Billing History &amp; Invoices
        </CardTitle>
      </CardHeader>
      <CardContent className="p-0">
        {!items.length && !error && !loading && (
          <p className="p-8 text-center text-xs text-muted-foreground">
            Invoices appear after the first payment.
          </p>
        )}
        {items.length > 0 && (
          <div
            className="overflow-auto"
            role="region"
            aria-label="Invoices"
            tabIndex={0}
          >
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Invoice Number</TableHead>
                  <TableHead>Billing Date</TableHead>
                  <TableHead>Amount Billed</TableHead>
                  <TableHead>Payment Status</TableHead>
                  <TableHead className="text-right">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((inv) => {
                  const hosted = stripeURL(inv.hosted_invoice_url),
                    pdf = stripeURL(inv.invoice_pdf);
                  return (
                    <TableRow key={inv.id}>
                      <TableCell className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">
                        {inv.number || "Pending"}
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground">
                        {date(inv.created * 1000)}
                      </TableCell>
                      <TableCell className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">
                        {inv.currency.toUpperCase()}{" "}
                        {(inv.amount_due / 100).toFixed(2)}
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline">
                          {inv.status || "Unavailable"}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        {hosted && (
                          <a
                            className="inline-flex min-h-11 items-center underline px-2"
                            target="_blank"
                            rel="noopener noreferrer"
                            href={hosted}
                          >
                            View invoice
                          </a>
                        )}
                        {pdf && (
                          <a
                            className="inline-flex min-h-11 gap-1 items-center underline px-2"
                            target="_blank"
                            rel="noopener noreferrer"
                            href={pdf}
                          >
                            <Download className="w-3.5 h-3.5" />
                            Download PDF
                          </a>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        )}
        {loading ? (
          <p role="status" className="p-4">
            Loading invoices…
          </p>
        ) : error ? (
          <div role="alert" className="p-4">
            {error}
            <Button
              onClick={() => {
                setError("");
                setLoading(true);
                setRetry((n) => n + 1);
              }}
            >
              Retry invoices
            </Button>
          </div>
        ) : (
          next && (
            <Button
              className="m-4"
              onClick={() => {
                setLoading(true);
                setCursor(next);
              }}
            >
              Load more
            </Button>
          )
        )}
      </CardContent>
    </Card>
  );
}
