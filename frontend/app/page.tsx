import { headers } from "next/headers";
import { publicMetadata } from "../components/marketing/metadata";
import { Site } from "../components/marketing/Site";
import { Landing } from "../components/marketing/Landing";

export const metadata = publicMetadata("/");
export default async function Page() {
  return (
    <Site path="/">
      <Landing nonce={(await headers()).get("x-nonce") || ""} />
    </Site>
  );
}
