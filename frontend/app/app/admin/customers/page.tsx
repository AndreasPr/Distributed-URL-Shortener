import { DevelopmentPage } from "../../../../components/DevelopmentPage";

export const metadata = {
  title: "Customers",
  robots: { index: false, follow: false },
};

export default function Page() {
  return (
    <DevelopmentPage
      admin
      heading="Customer & Tenant Directory"
      description="This directory would help platform administrators find workspaces and inspect their plan limits."
      current="The review queue is available for investigating flagged links."
      href="/flagged"
      label="Review queue"
    />
  );
}
