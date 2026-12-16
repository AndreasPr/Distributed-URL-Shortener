// Run only in an isolated temporary frontend copy. Never install fault routes in the app.
import {
  readFileSync,
  writeFileSync,
  mkdirSync,
  renameSync,
  realpathSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, sep } from "node:path";
if (
  !realpathSync(".").startsWith(realpathSync(tmpdir()) + sep) ||
  process.env.SYSTEM_ERROR_FIXTURE !== "true"
)
  throw Error(
    "Requires a temporary frontend copy with SYSTEM_ERROR_FIXTURE=true",
  );
for (const dir of [
  "app/about",
  "app/forgot-password",
  "app/app/fixture-retry",
]) {
  mkdirSync(dir, { recursive: true });
  writeFileSync(
    join(dir, "page.tsx"),
    `"use client";
  export default function Page(){
    if(typeof window!=="undefined" && !document.documentElement.hasAttribute("data-recovered")) throw Error("PRIVATE_BOUNDARY_FIXTURE_DETAIL");
    return <main><h1>Recovered screen</h1></main>;
  }`,
  );
}
for (const route of [
  "dashboard",
  "links",
  "links/[code]",
  "analytics",
  "app/bio",
  "app/settings/members",
  "app/settings/audit",
  "app/keys",
  "settings",
  "blog",
  "docs",
]) {
  const file = join("app", route, "page.tsx");
  if (readFileSync(file, "utf8").includes("./real-screen")) continue;
  renameSync(file, join("app", route, "real-screen.tsx"));
  writeFileSync(
    file,
    `import Screen from "./real-screen";
 import { headers } from "next/headers";
 export default async function Page(${route === "links/[code]" ? 'props: PageProps<"/links/[code]">' : ""}){
  const port=(await headers()).get("x-test-gate");
  if(port && /^\\d{1,5}$/.test(port)) await fetch("http://127.0.0.1:"+Number(port),{cache:"no-store"});
  return <Screen ${route === "links/[code]" ? "{...props}" : ""}/>;
 }`,
  );
}
