import assert from "node:assert/strict";
import test from "node:test";
import { rupeesToPaise, assetPath } from "../../lib/configuration.ts";

test("rupee input converts to exact bounded integer paise", () => {
  assert.equal(rupeesToPaise("250.00"), 25000);
  assert.equal(rupeesToPaise("0.10"), 10);
  assert.equal(rupeesToPaise("275.5"), 27550);
  assert.equal(rupeesToPaise("100000"), 10000000);
  for (const input of ["0", "-1", "1.001", "NaN", "Infinity", "1e3", "100000.01", " 250", "1,000"]) assert.throws(() => rupeesToPaise(input));
});

test("menu asset reference resolves only to allowlisted local files", () => {
  assert.equal(assetPath("pizza.jpg"), "/menu-assets/pizza.jpg");
  for (const asset of [null, "https://example.com/dish.jpg", "../private", "pizza.jpg?x=1"]) assert.equal(assetPath(asset), "/menu-assets/placeholder.svg");
});
