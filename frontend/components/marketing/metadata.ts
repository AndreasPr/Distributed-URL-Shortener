import type { Metadata } from "next";
import { contentFor, siteOrigin } from "../../lib/content/public-pages";
export function publicMetadata(path: string): Metadata {
  const content = contentFor(path);
  const title = `${content.title.replace(/\.$/, "")} | Relaymark`;
  const url = new URL(path, siteOrigin).href;
  return {
    title:
      path === "/" ? { absolute: title } : content.title.replace(/\.$/, ""),
    robots: { index: true, follow: true },
    description: content.lead.text,
    alternates: { canonical: url },
    openGraph: {
      title,
      description: content.lead.text,
      url,
      type: "website",
      images: ["/opengraph-image"],
    },
    twitter: {
      card: "summary_large_image",
      images: ["/opengraph-image"],
      title,
      description: content.lead.text,
    },
  };
}

export function privateMetadata(title: string, description: string): Metadata {
  return {
    title,
    description,
    robots: { index: false },
    openGraph: { title, description, images: ["/opengraph-image"] },
  };
}
