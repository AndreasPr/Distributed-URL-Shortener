import { publicMetadata } from "../../components/marketing/metadata";
import { Site } from "../../components/marketing/Site";
import { Pricing } from "../../components/marketing/Plans";

export const metadata = publicMetadata("/pricing");
export default function Page() {
  return (
    <Site path="/pricing">
      <Pricing />
    </Site>
  );
}
