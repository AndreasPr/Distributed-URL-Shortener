import { headers } from "next/headers";
import { publicMetadata } from "../components/marketing/metadata";
import { StructuredData } from "../components/marketing/StructuredData";
import { Site } from "../components/marketing/Site";
import { Landing } from "../components/marketing/Landing";

export const metadata = publicMetadata("/");
export default async function Page() {
  return (
    <Site path="/">
      <StructuredData />
      <Landing nonce={(await headers()).get("x-nonce") || ""} />
    </Site>
  );
}
