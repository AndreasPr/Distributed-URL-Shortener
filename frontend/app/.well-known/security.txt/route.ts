import { siteOrigin } from "../../../lib/content/public-pages";

export const dynamic = "force-dynamic";

export function GET() {
  const address = process.env.ABUSE_CONTACT_EMAIL?.trim();
  const contact =
    address && /^[\w.+-]+@[\w.-]+\.[a-z]+$/i.test(address)
      ? "mailto:" + address
      : siteOrigin + "/abuse";
  return new Response(
    [
      "Contact: " + contact,
      "Policy: " + siteOrigin + "/security",
      "Expires: 2027-11-30T00:00:00Z",
      "",
    ].join("\n"),
    { headers: { "Content-Type": "text/plain; charset=utf-8" } },
  );
}
