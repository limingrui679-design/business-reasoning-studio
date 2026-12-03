import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { mixAnalysis } from "../docs/mix.js";

const { transfer } = JSON.parse(
  readFileSync(new URL("../docs/cases.json", import.meta.url)),
);
test("Every common mix stays in the analytic range and components sum to the observed gap", () => {
  for (const item of transfer) {
    const a = mixAnalysis(item, 0);
    const b = mixAnalysis(item, 1);
    assert.ok(Math.abs(a.raw - a.within - a.mix) < 1e-12);
    for (let tick = 0; tick <= 100; tick++) {
      const w = tick / 100;
      const estimate = mixAnalysis(item, w).adjusted;
      assert.ok(
        Math.abs(estimate - ((1 - w) * a.adjusted + w * b.adjusted)) < 1e-12,
      );
    }
    assert.throws(() => mixAnalysis(item, 1.1));
  }
});
