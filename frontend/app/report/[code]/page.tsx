import { Site } from "../../../components/marketing/Site";
import { privateMetadata } from "../../../components/marketing/metadata";
export async function generateMetadata({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const url = "/report/" + encodeURIComponent((await params).code);
  const meta = {
    ...privateMetadata("Report a link", "Submit a category for review."),
    referrer: "no-referrer" as const,
  };
  return {
    ...meta,
    alternates: { canonical: url },
    openGraph: { ...meta.openGraph, url },
  };
}
import { headers } from "next/headers";
import { ReportPage } from "../../../components/TrustPages";
export default async function Page({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const { code } = await params;
  return (
    <Site path="/report">
      <ReportPage code={code} nonce={(await headers()).get("x-nonce") || ""} />
    </Site>
  );
}
