import { PublicPage, publicMetadata } from "../components/public/PublicPage";
export const metadata = publicMetadata("/");
import {headers} from "next/headers";
import QuickShorten from "../components/QuickShorten";
export default async function Page() {
  return <PublicPage path="/"><QuickShorten nonce={(await headers()).get("x-nonce")||""}/></PublicPage>;
}
