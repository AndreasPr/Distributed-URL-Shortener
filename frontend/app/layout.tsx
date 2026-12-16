import { headers } from "next/headers";
import "./globals.css";
import { designFont } from "../lib/design-font";
import { siteOrigin } from "../lib/content/public-pages";
import { Providers } from "../components/Providers";

import { AppShell } from "../components/AppShell";
import Link from "next/link";
import React from "react";
import type { Metadata } from "next";

export const metadata: Metadata = {
  metadataBase: new URL(siteOrigin),
  title: {
    default: "Relaymark | Short links and click analytics",
    template: "%s | Relaymark",
  },
  robots: { index: false, follow: false },
  description:
    "Create short links, share QR codes and track clicks with your team.",
  icons: { icon: "/icon.svg", apple: "/apple-touch-icon.png" },
  openGraph: {
    title: "Relaymark",
    description:
      "Create short links, share QR codes and track clicks with your team.",
    images: ["/opengraph-image"],
  },
  twitter: { card: "summary_large_image" },
};

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={designFont.variable} suppressHydrationWarning>
      <body>
        <Providers nonce={(await headers()).get("x-nonce") || ""}>
          <AppShell
            footer={
              <footer className="flex gap-4 p-6 text-sm">
                <Link href="/terms">Terms</Link>
                <Link href="/privacy">Privacy</Link>
                <Link href="/abuse">Abuse contact</Link>
              </footer>
            }
          >
            {children}
          </AppShell>
        </Providers>
      </body>
    </html>
  );
}
