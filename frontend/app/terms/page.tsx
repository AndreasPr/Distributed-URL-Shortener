import { LegalPage } from "../../components/LegalPage";
import Link from "next/link";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/terms");
export default function Page() {
  return (
    <LegalPage
      path="/terms"
      notice="Template, not legal advice. The operator must review and adapt this before public service launch."
      sections={[
        [
          "Scope",
          "These terms describe the links and workspace tools available on this installation.",
        ],
        [
          "Sharing links",
          "A short address sends visitors to the destination selected by its creator. Review the address before sharing it.",
        ],
        [
          "Responsible use",
          <p key="Responsible use">
            Do not use Relaymark for phishing, malware, spam, impersonation,
            unlawful content, or attempts to evade abuse controls. You are
            responsible for destinations you submit.
          </p>,
        ],
        [
          "Automation",
          "Treat API keys as passwords. Review what an agent will create before giving it write access.",
        ],
        [
          "Creating links",
          <p key="Creating links">
            When enabled, anonymous quick links last seven days. Workspace link
            creation requires an active verified account or its authorized API
            key. The free plan defaults to 20 creations per user per UTC day and
            200 non-deleted links per workspace. The operator may configure
            different limits.
          </p>,
        ],
        ["Ownership", "Use only content and names you are entitled to share."],
        ["Payment", "When billing is enabled, workspace owners use Stripe-hosted checkout and manage subscriptions through Stripe."],
        [
          "Suspension",
          "A suspended account cannot sign in. Its links and keys can be disabled.",
        ],
        [
          "Review and availability",
          <p key="Review and availability">
            Automated checks are imperfect. Links can be warned about, disabled
            or removed after review. Availability and retention are not
            guaranteed by this deployment. There is no uptime
            commitment.
          </p>,
        ],
        [
          "Service limits",
          "Keep a copy of important destinations. Queued clicks can be lost when the service restarts.",
        ],
        [
          "Disputes",
          "Ask the operator about applicable terms and jurisdiction. This template does not select a governing law.",
        ],
        [
          "Contact",
          <p key="Contact">
            Report suspected abuse through{" "}
            <Link className="underline" href="/abuse">
              the abuse contact
            </Link>
            . See{" "}
            <Link className="underline" href="/privacy">
              privacy and data rights
            </Link>
            .
          </p>,
        ],
      ]}
    />
  );
}
