import { DevelopmentPage } from "../../../../components/DevelopmentPage";

export const metadata = {
  title: "Admin overview",
  robots: { index: false, follow: false },
};

export default function Page() {
  return (
    <DevelopmentPage
      admin
      heading="Cluster Telemetry & Health"
      description="This overview would bring service health and operational signals together."
      current="The health page already shows service checks and current controls."
      href="/health"
      label="Service health"
    />
  );
}
