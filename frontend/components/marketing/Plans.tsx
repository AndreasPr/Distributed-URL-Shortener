import { AlertTriangle, Check } from "lucide-react";
import { freeDefaults as free } from "../../lib/entitlements";
import { Card } from "../ui/card";
import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "../ui/table";
import { Action, Label, FAQ, SectionHeader } from "./Parts";
import { Panels } from "./Interactions";

const limits = [
  ["Links per user per day", free.daily],
  ["Links per workspace", free.total],
  ["Workspace members", free.members],
  ["API keys per workspace", free.api_keys],
  ["Bio pages per workspace", free.bio_pages],
  ["Links per bio page", free.bio_links],
  ["Rows per CSV import", free.bulk_rows],
  ["QR code downloads", "PNG and SVG"],
  ["Custom aliases", true],
  ["UTM builder", true],
  ["Click analytics", true],
  ["Password protection", free.password_enabled],
  ["Audit history", true],
  ["MCP server", "Self-hosted"],
] as const;
const plans = {
  Free: [
    "Individuals & small teams",
    "Create links, share QR codes and track clicks in one workspace.",
  ],
  Pro: [
    "Creators & publishers",
    "A planned option for people managing a growing collection of links.",
  ],
  Developer: [
    "Developers & AI agents",
    "A planned option for teams building automated workflows.",
  ],
  Team: [
    "Shared workspaces",
    "A planned option for organizations coordinating multiple contributors.",
  ],
};
function PricingCard({
  name,
  compact,
}: {
  name: keyof typeof plans;
  compact: boolean;
}) {
  const active = name === "Free";
  return (
    <Card
      data-plan={name}
      className={
        "panel relative overflow-visible gap-0 p-6 justify-between " +
        (active ? "border-blue-600! ring-blue-500" : "ring-0")
      }
    >
      <div>
        {active && (
          <div className="absolute -top-3">
            <Label>Available now</Label>
          </div>
        )}
        <h3 className="text-base font-bold">{name}</h3>
        <p className="mt-1 text-xs text-blue-700 dark:text-blue-400 font-medium">
          {plans[name][0]}
        </p>
        <p className="mt-2 text-xs font-medium text-muted-foreground leading-relaxed min-h-9">
          {plans[name][1]}
        </p>
        <p className="mt-5 pb-5 border-b text-3xl font-extrabold font-mono">
          {active ? "Free" : "Planned"}
        </p>
        <p className="mt-5 text-[11px] font-semibold uppercase tracking-wider">
          {active ? "Included by default" : "Still to be confirmed"}
        </p>
        <ul className="mt-2.5 space-y-2 text-xs leading-snug">
          {(active
            ? limits
                .slice(0, compact ? 5 : 9)
                .map(([label, value]) =>
                  typeof value === "number"
                    ? value + " " + label.toLowerCase()
                    : label,
                )
            : [
                "Launch date",
                "Pricing",
                "Link allowances",
                "Workspace limits",
                "Feature availability",
              ]
          ).map((item) => (
            <li key={item} className="flex gap-2 items-start">
              {active ? (
                <Check className="size-3.5 mt-0.5 text-primary" aria-hidden />
              ) : (
                <span aria-hidden>–</span>
              )}
              {item}
            </li>
          ))}
        </ul>
      </div>
      <div className="mt-4 pt-4 text-center text-xs text-muted-foreground">
        {active ? (
          <Action href="/signup">Start Free</Action>
        ) : (
          "Not available for purchase"
        )}
      </div>
    </Card>
  );
}
export function Plans({ group }: { group?: "personal" | "developer" }) {
  const visible = (["Free", "Pro", "Team", "Developer"] as const).filter(
    (name) => !group || name !== (group === "personal" ? "Developer" : "Pro"),
  );
  return (
    <div
      className={
        group
          ? "grid md:grid-cols-3 gap-6"
          : "grid sm:grid-cols-2 lg:grid-cols-4 gap-4"
      }
    >
      {visible.map((name) => (
        <PricingCard name={name} compact={!group} key={name} />
      ))}
    </div>
  );
}
export function Pricing() {
  return (
    <div
      data-pricing=""
      className="w-full space-y-16 py-12 px-4 sm:px-6 max-w-7xl mx-auto"
    >
      <SectionHeader path="/pricing" label="CLEAR & HONEST PRICING">
        Free includes link management, QR codes and API access. Compare the
        current limits with our plans for the future.
      </SectionHeader>
      <Panels
        label="Plan audience"
        names={["Personal & Business", "Developer & AI Agents"]}
        panels={(["personal", "developer"] as const).map((group) => (
          <div key={group} className="space-y-12">
            <div className="flex items-center justify-center gap-3 text-xs text-muted-foreground">
              Monthly{" "}
              <button
                aria-label="Annual billing"
                disabled
                role="switch"
                aria-checked={false}
                className="w-11"
              >
                <span className="block rounded-full bg-slate-300 dark:bg-slate-700 p-1">
                  <span className="block rounded-full bg-white size-4" />
                </span>
              </button>{" "}
              Annual <Label>Planned</Label>
            </div>
            <Plans group={group} />
          </div>
        ))}
      />
      <div className="p-4 rounded-lg border border-amber-300 dark:border-amber-800/50 bg-amber-50 dark:bg-amber-950/20 flex items-start gap-3 text-xs text-amber-900 dark:text-amber-200 max-w-3xl mx-auto">
        <AlertTriangle className="size-4 shrink-0" aria-hidden />
        <div className="space-y-1">
          <p className="font-semibold">How creation limits work</p>
          <p className="leading-relaxed text-[11px]">
            Wait for the daily allowance to reset or delete links to make space
            in a full workspace. Archived links still count. Check Settings for
            your current limits.
          </p>
        </div>
      </div>
      <section className="space-y-4">
        <div className="text-center max-w-lg mx-auto">
          <h2 className="text-xl font-bold tracking-tight">
            Side-by-Side Feature Comparison
          </h2>
          <p className="text-xs text-muted-foreground mt-2">
            Free defaults are shown below. Future limits are undecided.
          </p>
        </div>
        <div
          className="rounded-lg border bg-card overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Plan comparison"
        >
          <Table>
            <TableHeader>
              <TableRow>
                {[
                  "Feature or Capability",
                  "Free",
                  "Pro",
                  "Developer",
                  "Team",
                ].map((h) => (
                  <TableHead key={h}>{h}</TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {limits.map(([label, value]) => (
                <TableRow key={label}>
                  <TableCell>{label}</TableCell>
                  <TableCell>
                    {value === true ? (
                      <>
                        <Check
                          aria-hidden
                          className="size-4 text-emerald-700 dark:text-emerald-400"
                        />
                        <span className="sr-only">Included</span>
                      </>
                    ) : (
                      value
                    )}
                  </TableCell>
                  {["Pro", "Developer", "Team"].map((t) => (
                    <TableCell key={t}>Planned</TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </section>
      <FAQ pricing />
    </div>
  );
}
