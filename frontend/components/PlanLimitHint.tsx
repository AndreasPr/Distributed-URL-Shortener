"use client";
import Link from "next/link";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { useDemoMode } from "../lib/auth/demo-route";

export function UpgradePrompt({ message }: { message: string | null }) {
  const shared = useWorkspaceIdentity();
  const demo = useDemoMode();
  if (
    demo ||
    process.env.NEXT_PUBLIC_BILLING_ENABLED !== "true" ||
    !(
      message?.startsWith("Plan limit reached (") ||
      message === "Your plan limit has been reached."
    )
  )
    return null;
  return shared?.identity?.role === "owner" ? (
    <Link className="block underline" href="/app/settings/billing">
      Upgrade plan
    </Link>
  ) : (
    <span className="block">Ask the workspace owner to upgrade.</span>
  );
}

export function PlanLimitHint({ message }: { message: string | null }) {
  return (
    <>
      {message?.startsWith("Plan limit reached (") && (
        <Link className="block underline" href="/settings#usage">
          View workspace usage
        </Link>
      )}
      <UpgradePrompt message={message} />
    </>
  );
}
