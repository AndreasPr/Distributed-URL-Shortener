import { headers } from "next/headers";
import { siteOrigin } from "../../lib/content/public-pages";
import { articleDate } from "../../lib/content/public-dates";

export async function StructuredData({
  post,
}: {
  post?: { path: string; title: string; lead: { text: string } };
}) {
  const nonce = (await headers()).get("x-nonce") || undefined;
  const description =
    "Create short links, share QR codes and track clicks with your team.";
  const items = post
    ? [
        {
          "@type": "Article",
          headline: post.title,
          description: post.lead.text,
          url: siteOrigin + post.path,
          datePublished: articleDate,
        },
      ]
    : [
        { "@type": "WebSite", name: "Relaymark", url: siteOrigin, description },
        {
          "@type": "SoftwareApplication",
          name: "Relaymark",
          description,
          offers: {
            "@type": "Offer",
            name: "Free",
            price: 0,
            priceCurrency: "USD",
          },
        },
      ];
  return (
    <>
      {items.map((item) => (
        <script
          key={item["@type"]}
          nonce={nonce}
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: JSON.stringify({
              "@context": "https://schema.org",
              ...item,
            }).replace(/</g, "\\u003c"),
          }}
        />
      ))}
    </>
  );
}
