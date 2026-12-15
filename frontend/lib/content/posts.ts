import { contentFor } from "./public-pages";
export const posts = [
  {
    slug: "shared-limits",
    category: "Abuse prevention",
    source: "anonymous-shorten",
    paragraphs: [
      "When two visitors reach our server through the same proxy, both can appear to come from one address. If we treated that address as a person, a single busy visitor could use up everyone’s allowance.",
      "We keep quick links off by default. When enabled, we count attempts before calling Turnstile. After a successful challenge we reserve capacity for the minute and the UTC day together. Screening can still reject the destination. We spend that reservation even on a rejection so expensive work stays bounded.",
      "This trades fairness for a predictable ceiling. One visitor can exhaust the shared budget. A Redis restart can clear counters, and if Redis cannot answer we refuse new quick links. Existing links expire after seven days.",
    ],
  },
  {
    slug: "agent-labels",
    category: "Automation",
    source: "agent-attribution",
    paragraphs: [
      "A teammate asked to investigate a link can start with its creation channel. We record this at creation because the destination and the click history tell us nothing about the client that submitted it.",
      "For a signed-in session we record human. With an API key we record api unless the request includes X-Relaymark-Client: mcp. Our MCP server sends that value, so the dashboard can display Agent alongside an optional label. We apply the same rule to bulk imports and new bio links.",
      "Another key holder could send exactly the same header. We never use the label to grant access or to decide who clicked a link. Older records stay unknown because we cannot reconstruct their origin.",
    ],
  },
  {
    slug: "pausing-writes",
    category: "Reliability",
    source: "kill-switches",
    paragraphs: [
      "When an import starts consuming too much capacity, we want to pause new imports while people keep opening existing links. Checking a settings table on every redirect would add a database dependency to that request.",
      "We keep a snapshot in each process. A background task refreshes it every five seconds by default. A runtime restriction can disable a capability, but cannot turn on something disabled at deployment.",
      "The trade-off is delay. Another worker may keep its old view until the next refresh. When a refresh fails we keep the last successful snapshot. Before the first successful read we use the environment, so we disable a feature there when it must stay off.",
    ],
  },
].map((post) => ({ ...post, ...contentFor("/blog/" + post.slug) }));
