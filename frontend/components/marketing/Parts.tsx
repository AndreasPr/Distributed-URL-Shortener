import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { CodePanel } from "./CodePanel";
import { contentFor } from "../../lib/content/public-pages";
import { createExample } from "../../lib/marketing";
import { freeDefaults as free } from "../../lib/entitlements";
import { Accordion } from "./Interactions";

export function Action({
  href,
  children,
  outline = false,
  large = false,
  arrow = true,
}: {
  href: string;
  children: React.ReactNode;
  outline?: boolean;
  large?: boolean;
  arrow?: boolean;
}) {
  return (
    <Button
      asChild
      variant={outline ? "outline" : "default"}
      className={
        (large ? "px-6 text-sm " : "px-4 text-xs ") +
        (outline
          ? "border-slate-200! dark:border-white/10! bg-white! dark:bg-white/5! text-slate-900! dark:text-slate-100! shadow-xs hover:bg-slate-50! dark:hover:bg-white/10!"
          : "bg-brand text-paper hover:bg-brand-hover")
      }
    >
      <Link href={href}>
        {children}
        {arrow && <ArrowRight className="size-3.5" aria-hidden />}
      </Link>
    </Button>
  );
}
export function Label({
  children,
  neutral = false,
}: {
  children: React.ReactNode;
  neutral?: boolean;
}) {
  return (
    <Badge
      className={
        "text-[10px] font-medium leading-none rounded px-1.5 py-0.5 tracking-tight uppercase " +
        (neutral ? "bg-muted text-muted-foreground" : "bg-indigo-50 text-indigo-700 border border-indigo-200 dark:bg-indigo-950/40 dark:text-indigo-300 dark:border-indigo-800/50 font-mono")
      }
    >
      {children}
    </Badge>
  );
}
export function SectionHeader({
  path,
  label,
  children,
}: {
  path: string;
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="text-center max-w-2xl mx-auto space-y-4">
      <Label>{label}</Label>
      <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight">
        {contentFor(path).title}
      </h1>
      <p className="text-sm text-muted-foreground leading-relaxed">
        {children}
      </p>
    </div>
  );
}
export const curl = [
  'curl -X POST "$API_ORIGIN/shorten"',
  '  -H "X-API-Key: <YOUR_API_KEY>"',
  '  -H "Content-Type: application/json"',
  '  -d \'{"long_url":"https://example.org/guide"}\'',
].join(" \\\n");
export const mcp = createExample();
export function Example({
  caption = true,
  code = curl,
  title = "Create a short link",
  language,
}: {
  caption?: boolean;
  code?: string;
  title?: string;
  language?: string;
}) {
  return (
    <div className="example min-w-0">
      <CodePanel
        caption={caption}
        title={(language ?? (code === curl ? "BASH" : "JSON")) + " · " + title}
        code={code}
      />
    </div>
  );
}
export function FAQ({ pricing = false }: { pricing?: boolean }) {
  const items = [
    [
      "When do links expire?",
      "Set an expiry date when you create a workspace link, or leave it open-ended. When quick links are available, anonymous links expire after seven days.",
    ],
    [
      "Can I keep an anonymous link?",
      "No. Create a new link in your account to edit it or track clicks.",
    ],
    [
      "Which limits apply to API requests?",
      `By default, Free allows ${free.daily} new links per user each day and ${free.total} links per workspace. API keys share their owner’s allowance. If you receive HTTP 429, check Retry-After before trying again.`,
    ],
    [
      "What data is kept about my links?",
      "We store destinations and click history for active links. You can export your account data or request deletion. The privacy page explains retention and backups.",
    ],
    [
      "Can I download a QR code?",
      "Yes. Export an SVG for print or a PNG for sharing. The QR code points to your short link and stops working when the link does.",
    ],
    [
      "What happens when I delete a link?",
      "It stops redirecting. If you only want to tidy your dashboard, archive the link instead.",
    ],
  ];
  return (
    <section className="max-w-3xl mx-auto space-y-6">
      <div className="text-center space-y-2">
        <h2 className="text-2xl font-bold tracking-tight">
          {pricing ? "Pricing & Quota FAQs" : "Frequently Asked Questions"}
        </h2>
        <p className="text-xs text-muted-foreground">
          {pricing
            ? process.env.NEXT_PUBLIC_BILLING_ENABLED === "true"
              ? "Pro and Team offer monthly and yearly billing per workspace through Stripe Checkout."
              : "Free is available today. Paid plans are still being planned."
            : "Common questions about link expiration, QR codes and API limits."}
        </p>
      </div>
      <Accordion
        items={
          pricing
            ? [
                [
                  "Can I upgrade today?",
                  process.env.NEXT_PUBLIC_BILLING_ENABLED === "true"
                    ? "Yes. The workspace owner can check out through Stripe for Pro or Team and manage or cancel the subscription from Billing and Invoices. Stripe handles payment details. Relaymark never stores them."
                    : "No. There is no checkout, subscription or annual billing. Planned tiers have no announced price.",
                ],
                ...items,
              ]
            : items.slice(0, 3).concat([items[4]])
        }
      />
    </section>
  );
}
