// Plain words for the recommender's four scenarios (the "scenario" field of /recommendations metadata).
// The API decides the scenario: an unknown shopper is treated as a guest, so the words always match the picks.

export interface PicksCopy {
  title: string;
  lede: string;
  /** How the model made these picks, for the "Why these picks?" panel */
  why: string;
}

const COPY: Record<string, PicksCopy> = {
  "Pure Cold Start (Global Popularity)": {
    title: "Popular right now",
    lede: "You're browsing as a guest, so these are the items most people bought.",
    why: "The store knows nothing about you yet, so it ranks only by how often each item was bought.",
  },
  "Registered User (Home Feed)": {
    title: "Picked for you",
    lede: "Based on what this shopper bought before, and what shoppers with similar taste bought.",
    why: "Mostly taste: items bought by shoppers whose past orders look like this shopper's, with a little popularity.",
  },
  "Cold Start User + Active Item": {
    title: "You may also like",
    lede: "Items that look and read like the one you're viewing.",
    why: "You're a guest, so the product you're viewing leads: items with similar titles and brands, with some popularity.",
  },
  "Registered User + Active Item": {
    title: "You may also like",
    lede: "First, items like the one you're viewing. Then, picks for this shopper's taste.",
    why: "Two rows. The first only holds items similar to this product, ordered by the shopper's taste. The second is led by taste, with similar items and popularity mixed in.",
  },
};

/**
 * The heading and sentence for a set of picks.
 * Before the picks arrive there is no scenario yet, so guess it from what we sent.
 */
export function picksCopy(scenario: string | undefined, guess: { hasShopper: boolean; hasItem: boolean }): PicksCopy {
  if (scenario && COPY[scenario]) return COPY[scenario];
  if (guess.hasItem) {
    return guess.hasShopper ? COPY["Registered User + Active Item"] : COPY["Cold Start User + Active Item"];
  }
  return guess.hasShopper ? COPY["Registered User (Home Feed)"] : COPY["Pure Cold Start (Global Popularity)"];
}
