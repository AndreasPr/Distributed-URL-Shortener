import type { Metadata } from "next";
import { contentFor, siteOrigin } from "../../lib/content/public-pages";
export function publicMetadata(path: string): Metadata {
  const content = contentFor(path);
  const title = `Relaymark | ${content.title.replace(/\.$/, "")}`;
  const url = new URL(path, siteOrigin).href;
  return {
    title,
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
      title,
      description: content.lead.text,
    },
  };
}

export function privateMetadata(title: string, description: string): Metadata {
  return {
    title: "Relaymark | " + title,
    description,
    robots: { index: false },
    openGraph: { title, description, images: ["/opengraph-image"] },
  };
}
