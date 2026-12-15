import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/security");
import { Intro, Cards } from "../../components/marketing/Intro";
import { Action } from "../../components/marketing/Parts";
import { evidenceUrl } from "../../lib/content/public-pages";
export default function Page() {
  return (
    <Site path="/security">
      <div className="max-w-4xl w-full mx-auto py-12 px-4 sm:px-6 space-y-12">
        <Intro path="/security" label="Security" />
        <section className="space-y-5">
          <h2 className="font-bold uppercase tracking-wider">
            Security practices
          </h2>
          <Cards
            entries={[
              [
                "Session checks",
                "We verify signed tokens and require verified email for workspace writes.",
              ],
              [
                "Workspace permissions",
                "We check membership and key scopes. Hiding a control alone cannot protect data.",
              ],
              [
                "Password links",
                "We store salted scrypt hashes. Anyone with the password can share it.",
              ],
              [
                "Destination checks",
                "We screen links for suspicious patterns. Automated checks can miss threats or flag safe links.",
              ],
              [
                "Abuse review",
                "Reports enter a review queue. Moderators can disable a link or suspend its creator.",
              ],
              [
                "Request limits",
                "Shared counters constrain bursts. Visitors can share capacity behind a proxy.",
              ],
            ]}
          />
        </section>
        <section className="panel p-6 space-y-4 text-xs">
          <h2 className="text-lg font-bold">Responsible disclosure</h2>
          <p>
            Use the mailbox when configured. Describe the affected page without
            sending personal data or credentials.
          </p>
          <Action href="/contact">Contact us</Action>
        </section>
        <section className="space-y-3 text-sm">
          <h2 className="text-lg font-bold">How we verify this</h2>
          <p>
            On December 15, 2026, 212 browser tests passed on the previous
            release in a local build. One separate error fixture was skipped.
            These checks cover selected flows and cannot guarantee security.
          </p>
          <div className="flex flex-wrap gap-4">
            {["claims", "threat-model"].map((file, i) => (
              <a
                key={file}
                className="underline inline-flex items-center"
                href={evidenceUrl("docs/" + file + ".md")}
              >
                {i ? "Threat model" : "Test results and limits"}
              </a>
            ))}
          </div>
        </section>
      </div>
    </Site>
  );
}
