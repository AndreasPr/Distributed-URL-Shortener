import { LegalPage } from "../../components/LegalPage";
import Link from "next/link";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/privacy");
export default function Page() {
  return (
    <LegalPage
      path="/privacy"
      notice="Template, not legal advice. Deployment-specific processors, contacts and retention must be confirmed by the operator."
      sections={[
        [
          "Operator",
          "Ask the service operator who handles personal data for your installation.",
        ],
        [
          "Data we store",
          <p key="Data we store">
            The backend stores account email and profile metadata, workspace
            memberships, destination URLs, API-key hashes and metadata, click
            timestamps and counts, abuse verdicts and category-only reports, and
            security audit events. It does not store raw visitor IPs in click
            analytics. Rate-limit identifiers are hashed in short-lived Redis
            keys; the hosting and identity providers may independently process
            IP addresses in their logs.
          </p>,
        ],
        [
          "Workspace billing",
          "When billing is enabled, Stripe, Inc. processes payments and invoices. We send the workspace name and ID as metadata and the owner’s verified email address. You enter payment details on Stripe-hosted pages. Relaymark never receives or stores card numbers or bank details. We store Stripe customer, subscription and price identifiers, the plan, status, billing interval, period end, scheduled cancellation and past-due information. These workspace records can remain after account deletion. Processed event receipts are eligible for cleanup after 90 days. Pending receipts remain available for recovery.",
        ],
        [
          "Purpose",
          "We use these records to manage access, redirect links, process clicks and review abuse. The operator must establish the applicable legal basis.",
        ],
        [
          "Cookies",
          <p key="Cookies">
            Authentication cookies are essential. There are no advertising or
            tracking scripts. A theme preference may be stored locally. The
            Turnstile security widget is loaded only for forms that need it.
          </p>,
        ],
        [
          "Service providers",
          <p key="Service providers">
            Depending on the operator&apos;s deployment, processors may include
            Vercel (frontend), Render (API), Supabase (identity/database),
            Render Key Value (cache and event stream), Grafana Cloud
            (telemetry), and Cloudflare (Turnstile). These names describe
            deployment options, and may vary by installation. If Gemini is
            explicitly enabled, Google receives a capped domain/path without
            query or fragment; free-tier inputs may be used by that provider. Do
            not submit sensitive URL data.
          </p>,
        ],
        [
          "Locations",
          "Storage regions depend on the operator’s provider choices. Confirm them before submitting sensitive information.",
        ],
        [
          "Retention",
          <p key="Retention">
            Deleted accounts lose access immediately. The purge job removes
            their backend profile and links after 30 days, when the worker or
            operator runs it. Reports and audit events are retained for up to 90
            days plus scheduling delay; quota counters for 31 days. A one-way
            subject digest remains to prevent deleted identities from
            automatically recreating an account. Active links and analytics
            remain until deletion; broker copies, backups and provider identity
            records require the operator&apos;s separate retention and erasure
            procedures. The latest change to each runtime control is retained
            beyond the normal audit window.
          </p>,
        ],
        [
          "Your rights",
          <p key="Your rights">
            Signed-in users can export their data with GET /me/export and
            request deletion from Account. Shared-workspace owners must transfer
            ownership first. Contact the operator via{" "}
            <Link className="underline" href="/abuse">
              the abuse/contact page
            </Link>{" "}
            for provider-side deletion and privacy requests.
          </p>,
        ],
        [
          "Access controls",
          "Workspace roles restrict access to links and analytics. Avoid putting private information in URLs.",
        ],
        [
          "Privacy questions",
          "Use the abuse and privacy contact page to reach the operator.",
        ],
      ]}
    />
  );
}
