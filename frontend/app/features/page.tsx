import { publicMetadata } from "../../components/public/PublicPage";
import { Site } from "../../components/marketing/Site";
import { Features } from "../../components/marketing/Features";

export const metadata = publicMetadata("/features");
export default function Page() {
  return (
    <Site path="/features">
      <Features />
    </Site>
  );
}
