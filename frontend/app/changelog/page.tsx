import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/changelog");
import { Intro } from "../../components/marketing/Intro";
import { changelog } from "../../lib/content/changelog";
import { repository } from "../../lib/content/public-pages";
export default function Page() {
  return (
    <Site path="/changelog">
      <div className="w-full max-w-4xl mx-auto py-12 px-4 sm:px-6 space-y-12">
        <Intro path="/changelog" label="Changelog" />
        <div className="ml-3 border-l space-y-10">
          {changelog.map((item) => (
            <article key={item.pr} className="pl-7 relative space-y-2">
              <span className="absolute -left-1.5 top-1 size-3 rounded-full bg-blue-600" />
              <time className="text-xs font-mono text-muted-foreground">
                {item.date}
              </time>
              <h2 className="font-bold">{item.title}</h2>
              <a
                className="inline-flex items-center underline text-xs"
                href={repository + "/pull/" + item.pr}
              >
                Merged in #{item.pr}
              </a>
            </article>
          ))}
        </div>
      </div>
    </Site>
  );
}
