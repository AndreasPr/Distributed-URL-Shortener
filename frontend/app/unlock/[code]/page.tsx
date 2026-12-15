import { Site } from "../../../components/marketing/Site";
import { privateMetadata } from "../../../components/marketing/metadata";
export async function generateMetadata({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const url = "/unlock/" + encodeURIComponent((await params).code);
  const meta = {
    ...privateMetadata(
      "Password protected link",
      "Enter the link password to continue.",
    ),
    referrer: "no-referrer" as const,
  };
  return {
    ...meta,
    alternates: { canonical: url },
    openGraph: { ...meta.openGraph, url },
  };
}
import { UnlockPage } from "../../../components/UnlockPage";
export const dynamic = "force-dynamic";

export default async function Page({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  return (
    <Site path="/unlock">
      <UnlockPage code={(await params).code} />
    </Site>
  );
}
