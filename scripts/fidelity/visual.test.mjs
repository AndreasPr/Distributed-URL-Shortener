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
