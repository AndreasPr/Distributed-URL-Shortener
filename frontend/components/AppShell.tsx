"use client";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import { SessionLink } from "./SessionLink";
import { BrandMark } from "./Brand";
import { isPublicBioPath } from "../lib/bio";
import { publicPaths } from "../lib/content/public-pages";
import { hasNotFoundPage } from "../lib/system-page";
import { WorkspaceIdentityProvider } from "./WorkspaceIdentity";

const Shell = dynamic(() => import("./WorkspaceFrame"));

const isLegacy = (path: string) =>
  [
    "/login",
    "/signup",
    "/forgot-password",
    "/reset-password",
    "/terms",
    "/privacy",
    "/abuse",
  ].includes(path) ||
  path.startsWith("/unlock/") ||
  path.startsWith("/warn/") ||
  path.startsWith("/report/");
export function AppShell({
  children,
  footer,
}: {
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  const path = usePathname();
  const [notFound, setNotFound] = useState(false);
  useEffect(() => {
    const update = () => setNotFound(hasNotFoundPage());
    update();
    const observer = new MutationObserver(update);
    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, []);
  if (
    notFound ||
    publicPaths.includes(path) ||
    path === "/health" ||
    /^\/(warn|unlock|report)\/[^/]+$/.test(path)
  )
    return <>{children}</>;
  if (isLegacy(path))
    return (
      <>
        <a className="skip-content" href="#main-content">
          Skip to content
        </a>
        <header className="flex items-center justify-between border-b p-4">
          <Link href="/" className="brand-name">
            <BrandMark /> Relaymark
          </Link>
          <SessionLink />
        </header>
        <div id="main-content">
          {children}
          {footer}
        </div>
      </>
    );
  const realShell = path !== "/demo" && !path.startsWith("/demo/");
  const shell = (
    <Shell>
      {children}
      {footer}
    </Shell>
  );
  if (isPublicBioPath(path))
    return (
      <>
        <a className="skip-content" href="#main-content">
          Skip to content
        </a>
        <header className="p-4">
          <Link href="/" prefetch={false} className="brand-name">
            <BrandMark /> Relaymark
          </Link>
        </header>
        {children}
        {footer}
      </>
    );

  return realShell ? (
    <WorkspaceIdentityProvider>{shell}</WorkspaceIdentityProvider>
  ) : (
    shell
  );
}
