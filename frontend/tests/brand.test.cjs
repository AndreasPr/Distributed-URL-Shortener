const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const ts = require("typescript");
const sharp = require("sharp");
const { renderToStaticMarkup } = require("react-dom/server");
const read = (path) => fs.readFileSync(path, "utf8");

function icon() {
  const { outputText } = ts.transpileModule(read("components/Brand.tsx"), {
    compilerOptions: {
      jsx: ts.JsxEmit.ReactJSX,
      module: ts.ModuleKind.CommonJS,
    },
  });
  const exports = {};
  new Function("exports", "require", outputText)(exports, require);
  return renderToStaticMarkup(exports.BrandMark({}));
}

test("assets are generated from the product mark", async () => {
  const svg = icon();
  assert.match(read("app/globals.css"), /--brand: #1d4ed8;/);
  assert.equal(read("public/icon.svg").trim(), svg);
  assert.match(svg, /fill="#1d4ed8"/);
  assert.match(svg, /stroke="#ffffff"/);
  assert.match(read("app/opengraph-image.tsx"), /<BrandMark /);
  const expected = await sharp(Buffer.from(svg))
    .resize(180, 180)
    .raw()
    .toBuffer();
  const actual = await sharp("public/apple-touch-icon.png").raw().toBuffer();
  assert.ok(expected.equals(actual));
});

test("retired paint and arrow geometry stay out of frontend sources", () => {
  const banned = [
    "0f" + "766e",
    "5e" + "ead4",
    "11" + "5e59",
    "dc" + "f3ee",
    "M11 15" + "h11a5 5",
  ].map((x) => x.toLowerCase());
  function scan(dir) {
    for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
      const path = dir + "/" + item.name;
      if (item.isDirectory()) {
        if (
          ![
            "node_modules",
            ".next",
            "test-results",
            "playwright-report",
            "coverage",
            ".git",
            ".vercel",
          ].includes(item.name)
        )
          scan(path);
      } else if (
        item.isFile() &&
        !/\.(md|mdx|png|woff2?|tsbuildinfo)$|\/\.env/.test(path)
      ) {
        const source = read(path).toLowerCase();
        assert.ok(!banned.some((color) => source.includes(color)), path);
      }
    }
  }
  scan(".");
});
