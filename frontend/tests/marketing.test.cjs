const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs"),
  ts = require("typescript"),
  vm = require("node:vm");
const manifest = require("../lib/mcp-manifest.json");
const ctx = {
  exports: {},
  require: (name) => {
    assert.equal(name, "./mcp-manifest.json");
    return { __esModule: true, default: manifest };
  },
};
vm.runInNewContext(
  ts.transpileModule(fs.readFileSync("lib/marketing.ts", "utf8"), {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
    },
  }).outputText,
  ctx,
);
const { tenMinuteBins, createExample } = ctx.exports;
test("marketing example calls the real write tool without credentials", () => {
  const message = JSON.parse(createExample());
  assert.equal(message.method, "tools/call");
  assert.deepEqual(message.params, {
    name: "create_short_url",
    arguments: { long_url: "https://example.org/guide" },
  });
  assert.ok(
    manifest.some(
      (t) =>
        t.name === message.params.name &&
        t.writes &&
        t.required_scope === "write",
    ),
  );
});
test("sample chart puts boundary clicks in the next interval", () => {
  const times = [10, 0, 9, 59, 60].map((m) =>
    new Date(m * 60000).toISOString(),
  );
  assert.deepEqual([...tenMinuteBins(times)], [2, 1, 0, 0, 0, 1]);
  assert.deepEqual([...tenMinuteBins([])], [0, 0, 0, 0, 0, 0]);
});
