import assert from "node:assert/strict";
import test from "node:test";
import { compareBoxes } from "./visual.mjs";

function box(width, background = "white") {
  return { lengths: { width }, paint: { background } };
}

test("two pixels or five percent are inclusive, paint is exact", () => {
  const scores = compareBoxes(
    { a: box(12), b: box(100), c: box(100), d: box(10), e: box(10) },
    { a: box(14), b: box(105), c: box(106), d: box(10, "black"), f: box(10) },
  );
  assert.deepEqual(scores, {
    paired: 4,
    within: 2,
    outside: 2,
    unpaired: 2,
    misses: { c: ["width"], d: ["background"] },
  });
});

test("identical geometry in different landmarks is unpaired", () => {
  const scores = compareBoxes(
    { "/header-1/button-1": box(40) },
    { "/main-1/button-1": box(40) },
  );
  assert.equal(scores.paired, 0);
  assert.equal(scores.unpaired, 2);
});

import { createRequire } from "node:module";
import { captureVisual, compareVisual } from "./visual.mjs";
const { chromium } = createRequire(
  new URL("../../frontend/package.json", import.meta.url),
)("playwright");

test("identical captures score zero and a small offset beats another page", async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({
      viewport: { width: 390, height: 844 },
    });
    await page.setContent(
      '<aside aria-label="Service status">Notice</aside><main><section style="height:400px;background:navy"></section><section style="height:600px;background:orange"></section></main>',
    );
    const base = await captureVisual(page);
    const compare = async (sample) =>
      (await compareVisual(browser, base, sample)).pixels;
    const same = await compare(base);
    assert.deepEqual(
      [same.viewport, same.mean, same.worst, same.percent],
      [0, 0, 0, 0],
    );
    await page
      .locator("main")
      .evaluate((el) => (el.style.transform = "translateY(5px)"));
    const shift = await compare(await captureVisual(page));
    await page.setContent(
      '<main><article style="height:1000px;background:teal"></article></main>',
    );
    const other = await compare(await captureVisual(page));
    assert.ok(shift.viewport > 0 && shift.viewport < other.viewport / 10);
    assert.equal(shift.mean, 0);
    assert.equal(other.unpaired, 1);
    console.log({
      same: same.viewport,
      shift: shift.viewport,
      other: other.viewport,
    });
  } finally {
    await browser.close();
  }
});

test("different heights and an inserted notice preserve heading pairs", async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const capture = async (height, extra) => {
      await page.setContent(
        `<main><section style="height:${height}px"><h2>Plans</h2></section>${extra}<section style="height:180px"><h2>Help</h2></section></main>`,
      );
      return captureVisual(page);
    };
    const before = await capture(100, "");
    const after = await capture(250, "<section><h2>Notice</h2></section>");
    const { pixels } = await compareVisual(browser, before, after);
    assert.deepEqual(
      pixels.pairs.map(({ ref, app }) => [ref.name, app.name]),
      [
        ["plans", "plans"],
        ["help", "help"],
      ],
    );
    assert.equal(pixels.unmatched[0].name, "notice");
    assert.equal(pixels.pairs[1].score, 0);
  } finally {
    await browser.close();
  }
});
