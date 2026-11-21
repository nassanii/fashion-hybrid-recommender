import type { RecommendedProduct, SignalWeights } from "../api/types";

/** One of the three things the hybrid model mixes, in plain words. */
export interface Signal {
  /** Score of one product for this signal, 0 to 1 */
  scoreKey: keyof Pick<RecommendedProduct, "cf_score" | "cb_score" | "pop_score">;
  /** Share of this signal in the final score for a scenario */
  weightKey: keyof SignalWeights;
  label: string;
  hint: string;
  /** CSS modifier, also the signal's color (tokens.css) */
  tone: "taste" | "similar" | "popular";
}

/** In the order the model weighs them: alpha (CF), beta (CB), gamma (popularity). */
export const SIGNALS: Signal[] = [
  {
    scoreKey: "cf_score",
    weightKey: "alpha_cf",
    label: "Taste",
    hint: "Bought by shoppers with orders like yours (collaborative filtering)",
    tone: "taste",
  },
  {
    scoreKey: "cb_score",
    weightKey: "beta_cb",
    label: "Similar",
    hint: "Title and brand close to the product you're viewing (content-based)",
    tone: "similar",
  },
  {
    scoreKey: "pop_score",
    weightKey: "gamma_pop",
    label: "Popular",
    hint: "How often it was bought across the store",
    tone: "popular",
  },
];

/** 0.8213 → "82%" */
export function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}
