import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/contact");
import { Intro } from "../../components/marketing/Intro";
import { Action } from "../../components/marketing/Parts";
import { Mail, ShieldAlert } from "lucide-react";
export default function Page() {
  const address = process.env.ABUSE_CONTACT_EMAIL;
  return (
    <Site path="/contact">
      <div className="w-full mx-auto max-w-3xl px-4 sm:px-6 py-12 space-y-8">
        <Intro path="/contact" label="Get in touch" />
        <div className="p-4 rounded-xl border border-blue-200 dark:border-blue-800/40 bg-blue-50/60 dark:bg-blue-950/20 flex items-center gap-3 text-xs">
          <Mail aria-hidden className="size-8 rounded-lg bg-blue-600 p-2 text-white shrink-0" />
          Include the short code. Never send credentials, passwords or private
          URLs.
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {[
            <>
              <ShieldAlert />
              <h2 className="font-bold">Report a link</h2>
              <p>
                No account required. Enter the short code and choose a category.
              </p>
              <Action href="/abuse">Start a report</Action>
            </>,
            <>
              <Mail />
              <h2 className="font-bold">Privacy and abuse mailbox</h2>
              {address ? (
                <a
                  className="inline-flex items-center underline break-all"
                  href={"mailto:" + address}
                >
                  {address}
                </a>
              ) : (
                <p role="status">
                  The operator has not configured an abuse mailbox yet.
                </p>
              )}
              <Action href="/privacy" outline>
                Data rights
              </Action>
            </>,
          ].map((card, i) => (
            <section className="panel p-6 space-y-4 text-sm" key={i}>
              {card}
            </section>
          ))}
        </div>
      </div>
    </Site>
  );
}
