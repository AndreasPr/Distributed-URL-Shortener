"use client";
import { SystemPage } from "../../components/SystemPage";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return <SystemPage area="status" retry={reset} />;
}
