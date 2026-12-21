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
        <div className="ml-4 sm:ml-8 pl-6 sm:pl-8 border-l border-slate-200 dark:border-white/10 space-y-10">
          {changelog.map((item) => (
            <article key={item.pr} className="relative space-y-3">
              <span className="absolute -left-[31px] sm:-left-[39px] top-1.5 size-3.5 rounded-full border-2 border-white dark:border-[#07080c] bg-blue-600" />
              <time className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800/40">
                {item.date}
              </time>
              <div className="panel p-5 space-y-3">
                <h2 className="font-bold">{item.title}</h2>
                <a
                  className="inline-flex items-center underline text-xs"
                  href={repository + "/pull/" + item.pr}
                >
                  Merged in #{item.pr}
                </a>
              </div>
            </article>
          ))}
        </div>
      </div>
    </Site>
  );
}
