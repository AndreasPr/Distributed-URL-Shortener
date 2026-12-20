import { DevelopmentPage } from "../../../../components/DevelopmentPage";

export const metadata = {
  title: "Billing & Invoices",
  robots: { index: false, follow: false },
};

export default function Page() {
  return (
    <DevelopmentPage
      settings
      heading="Billing & Invoices"
      description="This area would manage plan changes and invoice history."
      current="Check your current workspace limits and usage in Settings."
      href="/settings#usage"
      label="Workspace usage"
    />
  );
}
