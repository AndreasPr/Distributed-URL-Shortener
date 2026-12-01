"use client";
import "./globals.css";
import { SystemPage } from "../components/SystemPage";
export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return <html lang="en"><body><SystemPage retry={reset} /></body></html>;
}
