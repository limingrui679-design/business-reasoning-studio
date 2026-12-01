import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  createAttempt,
  rates,
  standard,
  key,
  evaluate,
  submitDiagnostic,
  advanceClock,
  finishUntimed,
  oriented,
  submitTransfer,
} from "../docs/engine.js";
const data = JSON.parse(
  readFileSync(new URL("../docs/cases.json", import.meta.url)),
);
const now = "2026-12-01T12:00:00Z";
const made = (bytes = [0, 0, 0, 0], timed = true) =>
  createAttempt(bytes, { timed, id: "test-only", now });
test("published marginal counts and independently calculated common mix", () => {
  const { byGroup, common } = rates(data.training);
  assert.deepEqual(
    byGroup.map((g) => g.n),
    [2691, 1835],
  );
  assert.deepEqual(
    byGroup.map((g) => +(100 * standard(g.within, common)).toFixed(2)),
    [38.73, 43.0],
  );
  assert.throws(() => standard([0.2, 0.5], [0.4, 0.5]));
});
test("all sixteen balanced arm, case order and group-display allocations", () => {
  const seen = new Set();
  for (let i = 0; i < 16; i++) {
    const s = made([i, i >> 1, i >> 2, i >> 3]);
    seen.add(JSON.stringify([s.arm, s.order, s.flipped]));
  }
  assert.equal(seen.size, 16);
});
test("same active exposure; independent case ordering; first submissions immutable", () => {
  for (const arm of [0, 1])
    for (const order of [0, 1])
      for (const flip of [0, 1]) {
        let s = submitDiagnostic(
          made([arm, order, flip, 1 - flip]),
          { choice: "insufficient", reason: "I need the departments." },
          now,
        );
        assert.throws(() =>
          submitDiagnostic(s, { choice: "supports", reason: "overwrite" }, now),
        );
        assert.throws(() => finishUntimed(s));
        s = advanceClock(s, 59999);
        assert.equal(s.stage, "feedback");
        s = advanceClock(s, 9900);
        assert.equal(s.activeMs, 60000);
        assert.equal(s.stage, "transfer");
        for (const id of s.order) {
          const item = oriented(
            data.transfer.find((x) => x.id === id),
            s.flipped[id],
          );
          const k = key(item),
            a = {
              raw: k.raw,
              adjusted: k.adjusted,
              percentages: k.percentages.map((v) => +v.toFixed(1)),
              reason: "One origin mix for both carriers.",
            };
          assert.equal(evaluate(item, a).earned, 4);
          const original = s;
          s = submitTransfer(s, item, a, now);
          assert.equal(original.responses.length + 1, s.responses.length);
          assert.throws(() => submitTransfer(s, item, a, now));
        }
        assert.equal(s.stage, "complete");
      }
});
test("wrong answers retained; exact-rate tolerances and alternate access", () => {
  let s = finishUntimed(
    advanceClock(
      submitDiagnostic(
        made([0, 0, 0, 0], false),
        { choice: "supports", reason: "A large gap." },
        now,
      ),
      80124,
    ),
  );
  const item = data.transfer[0],
    k = key(item);
  const bad = {
    raw: k.adjusted,
    adjusted: k.raw,
    percentages: [0, 100],
    reason: "I chose the bigger marginal number.",
  };
  s = submitTransfer(s, item, bad, now);
  assert.equal(s.responses[0].reason, bad.reason);
  assert.equal(evaluate(item, bad).earned, 0);
  assert.equal(
    evaluate(item, {
      ...bad,
      percentages: [k.percentages[0] + 0.06, k.percentages[1] + 0.04],
    }).earned,
    1,
  );
  assert.throws(() =>
    submitTransfer(
      s,
      data.transfer[1],
      { ...bad, percentages: [NaN, 100] },
      now,
    ),
  );
});
