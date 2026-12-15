import { Site } from "../../components/marketing/Site";
export const metadata = {
  title: "Relaymark | System Health",
  description: "Current service checks and controls.",
  alternates: { canonical: "/health" },
  openGraph: {
    url: "/health",
    title: "System Health",
    description: "Current service checks and controls.",
  },
};
export default function HealthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <Site path="/health">{children}</Site>;
}
