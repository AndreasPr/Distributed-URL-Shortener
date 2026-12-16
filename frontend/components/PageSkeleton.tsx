import { Skeleton } from "./ui/skeleton";
import { Site } from "./marketing/Site";

const screens = {
  dashboard: ["Dashboard", 4, 2],
  links: ["Links", 0, 6],
  detail: ["Link detail", 1, 4],
  analytics: ["Analytics", 1, 6],
  bio: ["Bio page", 0, 5],
  members: ["Members", 0, 5],
  audit: ["Workspace audit", 0, 6],
  keys: ["API keys", 0, 5],
  settings: ["Settings", 1, 4],
  blog: ["Blog", 0, 3],
  docs: ["Quickstart", 0, 3],
} as const;

export function PageSkeleton({ screen }: { screen: keyof typeof screens }) {
  const [title, cards, rows] = screens[screen];
  const marketing = screen === "blog" || screen === "docs";
  const Main = marketing ? "div" : "main";
  const body = (
    <Main
      aria-busy="true"
      data-loading={screen}
      className="mx-auto min-h-screen w-full max-w-7xl space-y-6 p-4 sm:p-8"
    >
      <h1 className="text-xl font-bold">{title}</h1>
      <span role="status" className="sr-only">
        Loading {title}
      </span>
      {cards > 0 && (
        <div
          className={
            cards === 4 ? "grid gap-4 sm:grid-cols-2 xl:grid-cols-4" : ""
          }
        >
          {Array.from({ length: cards }, (_, i) => (
            <Skeleton key={i} className="h-36 rounded-xl" />
          ))}
        </div>
      )}
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton
          key={i}
          className={
            marketing || screen === "dashboard"
              ? "h-48 rounded-xl"
              : "h-16 rounded-lg"
          }
        />
      ))}
    </Main>
  );
  return marketing ? <Site path={"/" + screen}>{body}</Site> : body;
}
