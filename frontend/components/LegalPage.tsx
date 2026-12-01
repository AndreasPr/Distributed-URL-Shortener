import type { ReactNode } from "react";
import { designFont } from "../lib/design-font";
export function LegalPage({ title, children }: { title: string; children: ReactNode }) {
  return <main data-design="v2" className={`${designFont.variable} mx-auto max-w-3xl space-y-6 p-4 leading-relaxed sm:p-8`}>
    <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>{children}
  </main>;
}
