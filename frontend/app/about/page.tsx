import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/about");
import { Intro, Cards } from "../../components/marketing/Intro";
import { Action } from "../../components/marketing/Parts";
import { Mark } from "../../components/marketing/Mark";
export default function Page() {
  return (
    <Site path="/about">
      <div className="mx-auto w-full max-w-3xl py-12 px-4 sm:px-6 space-y-12">
        <Intro path="/about" label="Our story" />
        <section className="space-y-4 text-xs sm:text-sm leading-relaxed">
          <h2 className="text-lg font-bold">Why we built Relaymark</h2>
          <p>
            Printing a QR code takes seconds. Keeping the link useful after a
            menu changes, a teammate leaves or a campaign ends takes more work.
          </p>
          <p>
            We built Relaymark so teams can find the short link, see who created
            it and decide when it should expire. The same links work in a
            browser, a script or an MCP workflow.
          </p>
          <p>
            We separate opening a link from processing a click. A busy analytics
            worker can leave a chart behind even while the link still works.
            That is why we show click history separately from the destination.
          </p>
          <p>
            Try the demo to explore a workspace without connecting an account.
            Its sample links disappear when you reload.
          </p>
        </section>
        <section className="space-y-4">
          <h2 className="text-lg font-bold">Our principles</h2>
          <Cards
            entries={[
              [
                "Keep links useful",
                "Choose an expiry date or leave a workspace link open until you retire it.",
              ],
              [
                "Make access explicit",
                "Give each collaborator a role and each integration only the access it needs.",
              ],
              [
                "Explain warnings",
                "Show the destination host before asking a visitor to continue.",
              ],
              [
                "Show limits",
                "Check workspace usage and see which actions are paused.",
              ],
            ]}
          />
        </section>
        <section className="space-y-4 rounded-xl border p-6 bg-muted">
          <h2 className="text-sm font-bold uppercase tracking-wider">
            Who builds Relaymark
          </h2>
          <div className="panel flex items-center gap-4 p-6">
            <Mark />
            <div>
              <h3 className="text-base font-bold">Relaymark maintainers</h3>
              <p className="text-xs">
                We write about the decisions behind the product in our
                engineering notes.
              </p>
            </div>
          </div>
        </section>
        <div className="flex gap-3 flex-wrap justify-center">
          <Action href="/blog">Read the blog</Action>
          <Action href="/contact" outline>
            Contact us
          </Action>
        </div>
      </div>
    </Site>
  );
}
