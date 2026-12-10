"use client";
import { WorkspaceUsage } from "../../components/WorkspaceUsage";
import { SettingsNav } from "../../components/SettingsNav";
import { designFont } from "../../lib/design-font";
import { useSyncExternalStore } from "react";
import { useTheme } from "next-themes";
import { Button } from "../../components/ui/button";
const subscribe = () => () => {};
const clientReady = () => true;
const serverReady = () => false;

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const mounted = useSyncExternalStore(subscribe, clientReady, serverReady);
  return (
    <main data-design="v2" className={`${designFont.variable} mx-auto max-w-5xl space-y-6 p-4 sm:p-8`}>
      <SettingsNav />
      <h1 className="text-3xl font-semibold">Settings</h1>
      <section className="space-y-4 rounded-xl border bg-card p-6">
        <h2 className="text-xl font-semibold">Appearance</h2>
        <p className="text-muted-foreground">
          Choose a theme. Only this preference is saved in your browser; API
          keys and sample edits are not persisted.
        </p>
        <div className="flex flex-wrap gap-3">
          {["light", "dark", "system"].map((value) => (
            <Button
              key={value}
              variant="outline"
              aria-pressed={mounted && theme === value}
              onClick={() => setTheme(value)}
              className="capitalize"
            >
              {value}
            </Button>
          ))}
        </div>
      </section>
      <WorkspaceUsage />
    </main>
  );
}
