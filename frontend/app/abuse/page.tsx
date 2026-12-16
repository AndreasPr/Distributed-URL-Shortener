import { LegalPage } from "../../components/LegalPage";
import { ReportEntry } from "../../components/TrustPages";
import Link from "next/link";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/abuse");
export default function Page() {
  const contact = process.env.ABUSE_CONTACT_EMAIL;
  return (
    <LegalPage
      path="/abuse"
      notice="Template, not legal advice."
      sections={[
        [
          "Report a link",
          <>
            {" "}
            <p>
              The preferred way to report a Relaymark link is this form. Reports
              need no account and are protected by a security check.
            </p>{" "}
            <ReportEntry />
          </>,
        ],
        [
          "Contact",
          <>
            {" "}
            {contact ? (
              <p>
                Contact the operator:{" "}
                <a className="underline" href={`mailto:${contact}`}>
                  {contact}
                </a>
              </p>
            ) : (
              <p role="status">
                The operator has not configured an abuse mailbox yet. Public
                launch is not ready until this contact is set.
              </p>
            )}
          </>,
        ],
        [
          "What to include",
          <p key="What to include">
            Provide the short code and a concise explanation. Never send
            passwords, API keys or authentication tokens. Reports are reviewed;
            an automated warning alone does not establish abuse.
          </p>,
        ],
        [
          "Privacy",
          <Link key="privacy" className="underline" href="/privacy">
            Privacy and retention
          </Link>,
        ],
      ]}
    />
  );
}
