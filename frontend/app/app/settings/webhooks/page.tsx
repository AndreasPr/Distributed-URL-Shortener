import { DevelopmentPage } from "../../../../components/DevelopmentPage";

export const metadata = {
  title: "Webhooks & Events",
  robots: { index: false, follow: false },
};

export default function Page() {
  return (
    <DevelopmentPage
      settings
      heading="Webhook Endpoints"
      description="Webhook subscriptions would send workspace events to an HTTPS endpoint you choose."
      current="Use scoped API keys to read links and analytics today."
      href="/app/keys"
      label="API keys"
    />
  );
}
