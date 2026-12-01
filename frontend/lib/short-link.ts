/** Prefer the direct API origin until the deployed /s proxy passes its smoke check. */
export function shortLink(code: string): string {
  const base = process.env.NEXT_PUBLIC_SHORT_BASE_URL || process.env.NEXT_PUBLIC_API_URL || "";
  return base ? `${base.replace(/\/$/, "")}/${encodeURIComponent(code)}` : code;
}

const errorCopy: Record<number, [string, string]> = {
  404: ["Link not found", "This short link is unavailable. Check the address and try again."],
  410: ["Link expired", "This short link has expired and can no longer be opened."],
  451: ["Link blocked", "This link has been blocked by abuse controls."],
  503: ["Temporarily unavailable", "The service is temporarily unavailable. Please try again later."],
};
function proxyResponse(status: number, request?: Request, headers = new Headers()): Response {
  headers.set("Cache-Control", "no-store");
  const copy = errorCopy[status];
  if (copy && request?.headers.get("Accept")?.toLowerCase().includes("text/html")) {
    headers.set("Content-Type", "text/html; charset=utf-8");
    return new Response(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${copy[0]} · Relaymark</title></head><body><main><h1>${copy[0]}</h1><p>${copy[1]}</p><a href="/">Home</a></main></body></html>`, { status, headers });
  }
  return new Response(null, { status, headers });
}
export async function proxyShort(code: string, request?: Request): Promise<Response> {
  if (!/^[A-Za-z0-9_-]{1,32}$/.test(code)) return proxyResponse(404, request);
  try {
    const origin = new URL(process.env.API_ORIGIN || "");
    if (origin.username || origin.password || origin.pathname !== "/" || origin.search || origin.hash ||
        (origin.protocol !== "https:" && !(process.env.NODE_ENV !== "production" && origin.protocol === "http:"))) {
      return proxyResponse(503, request);
    }
    const upstream = await fetch(`${origin.origin}/${encodeURIComponent(code)}`, {
      redirect: "manual", cache: "no-store", signal: AbortSignal.timeout(10000),
      // Never forward browser credentials, cookies or spoofable forwarded-IP headers.
    });
    const headers = new Headers({ "Cache-Control": "no-store" });
    const location = upstream.headers.get("Location");
    if (location) headers.set("Location", location);
    const retry = upstream.headers.get("Retry-After");
    if (retry) headers.set("Retry-After", retry);
    await upstream.body?.cancel();
    return proxyResponse(upstream.status, request, headers);
  } catch {
    return proxyResponse(503, request);
  }
}
