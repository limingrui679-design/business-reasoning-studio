import { rates, standard } from "./engine.js";

export function mixAnalysis(item, firstShare) {
  if (item.strata.length !== 2) throw new Error("Two origins required");
  const {
    byGroup: [a, b],
  } = rates(item);
  const shared = [firstShare, 1 - firstShare];
  const adjusted = standard(a.within, shared) - standard(b.within, shared);
  // Symmetric decomposition uses both observed mixes and treats each carrier equally.
  const midMix = a.mix.map((x, i) => (x + b.mix[i]) / 2);
  const within = standard(a.within, midMix) - standard(b.within, midMix);
  const mix = a.mix.reduce(
    (sum, w, i) => sum + ((w - b.mix[i]) * (a.within[i] + b.within[i])) / 2,
    0,
  );
  const endpoints = a.within.map((x, i) => x - b.within[i]);
  return {
    total: a.n + b.n,
    raw: a.crude - b.crude,
    adjusted,
    within,
    mix,
    minimum: Math.min(...endpoints),
    maximum: Math.max(...endpoints),
  };
}
