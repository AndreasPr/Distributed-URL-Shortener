import { Site } from "../../../components/marketing/Site";
import { privateMetadata } from "../../../components/marketing/metadata";
export async function generateMetadata({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const url = "/warn/" + encodeURIComponent((await params).code);
  const meta = {
    ...privateMetadata(
      "Review this destination",
      "Check the host before continuing.",
    ),
    referrer: "no-referrer" as const,
  };
  return {
    ...meta,
    alternates: { canonical: url },
    openGraph: { ...meta.openGraph, url },
  };
}
import { WarningPage } from "../../../components/TrustPages";
export default async function Page({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const { code } = await params;
  return (
    <Site path="/warn">
      <WarningPage code={code} />
    </Site>
  );
}
