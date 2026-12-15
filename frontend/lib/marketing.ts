import manifest from "./mcp-manifest.json";

/** Only the write tool published in the generated manifest may appear here. */
export function createExample() {
  const tool = manifest.find(
    (item) =>
      item.name === "create_short_url" &&
      item.writes &&
      item.required_scope === "write",
  );
  if (!tool) throw new Error("MCP create tool missing from manifest");
  return JSON.stringify(
    {
      jsonrpc: "2.0",
      id: 1,
      method: "tools/call",
      params: {
        name: tool.name,
        arguments: { long_url: "https://example.org/guide" },
      },
    },
    null,
    2,
  );
}

/** Fixed width sample chart, starting at the first click. */
export function tenMinuteBins(timestamps: string[]) {
  const bins = Array<number>(6).fill(0);
  const times = timestamps
    .map((value) => Date.parse(value))
    .filter(Number.isFinite);
  const first = Math.min(...times);
  for (const time of times) {
    const index = Math.floor((time - first) / 600000);
    if (index < bins.length) bins[index]++;
  }
  return bins;
}
