import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/use-cases");
import { Intro } from "../../components/marketing/Intro";
import { Action, Label } from "../../components/marketing/Parts";
import { Users, Mail, QrCode, Calendar } from "lucide-react";
const cases = [
  [
    "Social media campaigns",
    "Profile · Stories · Videos · Live streams",
    "Share a single bio page and choose the order of its links.",
    "Publish a profile",
    "Reorder links",
    "/demo/app/bio",
    "Creator profile",
    "Share a reading list across channels.",
  ],
  [
    "Email newsletters",
    "Email · Campaigns · Newsletters",
    "Build campaign parameters before shortening each destination.",
    "Preview UTM tags",
    "Compare click counts",
    "/demo/dashboard",
    "Newsletter",
    "Use a different code for each issue.",
  ],
  [
    "Print and packaging",
    "Menus · Flyers · Packaging · Signs",
    "Encode the exact URL you want visitors to open.",
    "Choose contrast",
    "Download a static SVG",
    "/qr-codes",
    "Restaurant menu",
    "Scan a proof before printing a batch.",
  ],
  [
    "Live events",
    "Slides · Badges · Booths · Workshops",
    "Share resources for a limited time.",
    "Set an expiry",
    "Review click history",
    "/demo/dashboard",
    "Workshop",
    "Expire the handout link after the event.",
  ],
];
export default function Page() {
  return (
    <Site path="/use-cases">
      <div className="w-full max-w-7xl mx-auto space-y-16 py-12 px-4 sm:px-6">
        <Intro path="/use-cases" wide label="Use cases" />
        <div className="space-y-10">
          {cases.map(([title, sub, story, a, b, url, name, note], i) => {
            const Icon = [Users, Mail, QrCode, Calendar][i];
            return (
              <section
                key={title}
                className="panel p-6 sm:p-8 grid lg:grid-cols-12 gap-8 items-start"
              >
                <div className="lg:col-span-7 space-y-4">
                  <div className="flex items-center gap-2">
                    <Icon className="size-9 p-2 rounded-lg bg-muted" />
                    <div>
                      <h2 className="text-xl font-bold tracking-tight">
                        {title}
                      </h2>
                      <p className="text-xs font-mono text-muted-foreground">
                        {sub}
                      </p>
                    </div>
                  </div>
                  <p className="text-xs sm:text-sm leading-relaxed">{story}</p>
                  <ul className="text-xs space-y-2 list-disc pl-5">
                    <li>{a}</li>
                    <li>{b}</li>
                  </ul>
                  <Action href={url}>
                    {i === 2 ? "Create a QR code" : "Try the demo"}
                  </Action>
                </div>
                <div className="lg:col-span-5 p-5 rounded-xl border bg-muted text-sm space-y-4">
                  <Label>Sample</Label>
                  <div className="space-y-2 text-xs">
                    <strong>Scenario · {name}</strong>
                    <p>{note}</p>
                  </div>
                  <div className="space-y-2 border-t pt-3 text-xs">
                    <strong className="text-primary">Workflow</strong>
                    <p>
                      {a}, then {b.toLowerCase()}.
                    </p>
                  </div>
                  <p className="font-mono text-xs border-t pt-4">{sub}</p>
                </div>
              </section>
            );
          })}
        </div>
        <div className="text-center rounded-2xl border p-8 sm:p-10 space-y-4">
          <h2 className="text-xl font-bold">Ready to share your first link?</h2>
          <p className="text-xs sm:text-sm leading-relaxed max-w-xl mx-auto">
            Start with a workspace, invite a collaborator and choose a short
            address for the next link you share.
          </p>
          <Action href="/signup">Get started</Action>
        </div>
      </div>
    </Site>
  );
}
