import { LegalPage } from "../../components/LegalPage";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/cookies");
export default function Page() {
  return (
    <LegalPage
      path="/cookies"
      sections={[
        [
          "Redirects",
          "We do not place advertising cookies to count clicks. The service processes click events separately.",
        ],
        [
          "Sign-in",
          "Supabase Auth uses first-party cookies for session data and the temporary verifier that completes sign-in. Long session cookies can be split into parts. Blocking these cookies can prevent sign-in.",
        ],
        [
          "Theme",
          "The relaymark-theme preference lives in local storage. It is separate from your session cookies.",
        ],
        [
          "Third parties",
          "We do not add advertising trackers. Cloudflare Turnstile may run on protected forms. External sign-in providers have their own storage policies.",
        ],
        [
          "Your controls",
          "Sign out before clearing site data. You can remove cookies and local storage from browser settings.",
        ],
        [
          "Changes",
          "Check this notice again when your operator changes authentication or security providers.",
        ],
      ]}
    />
  );
}
