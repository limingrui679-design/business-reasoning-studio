import fs from "node:fs";
import { mixAnalysis } from "../docs/mix.js";

const cases = JSON.parse(
  fs.readFileSync(new URL("../docs/cases.json", import.meta.url)),
);
console.log(
  "case,eligible_flights,raw_gap_pp,within_airport_pp,composition_pp,min_common_mix_pp,max_common_mix_pp",
);
for (const item of cases.transfer) {
  const r = mixAnalysis(item, 0.5);
  if (Math.abs(r.raw - r.within - r.mix) > 1e-12)
    throw new Error("Components do not reproduce the observed gap");
  const metrics = [r.raw, r.within, r.mix, r.minimum, r.maximum].map((value) =>
    (100 * value).toFixed(4),
  );
  console.log([item.id, r.total, ...metrics].join(","));
}
