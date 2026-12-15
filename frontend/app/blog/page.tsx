import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/blog");
import { Articles } from "../../components/marketing/Articles";
import { Intro } from "../../components/marketing/Intro";
export default function Page() {
  return (
    <Site path="/blog">
      <div className="w-full max-w-4xl mx-auto py-12 px-4 sm:px-6 space-y-10">
        <Intro path="/blog" label="Blog" />
        <Articles />
      </div>
    </Site>
  );
}
