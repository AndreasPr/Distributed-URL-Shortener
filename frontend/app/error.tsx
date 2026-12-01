"use client";
import { SystemPage } from "../components/SystemPage";
export default function ErrorPage({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return <SystemPage retry={reset} />;
}
