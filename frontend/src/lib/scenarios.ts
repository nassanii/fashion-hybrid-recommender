// Plain words for the recommender's four scenarios (the "scenario" field of /recommendations metadata).
// The API decides the scenario: an unknown shopper is treated as a guest, so the words always match the picks.

export interface PicksCopy {
  title: string;
  lede: string;
}

const COPY: Record<string, PicksCopy> = {
  "Pure Cold Start (Global Popularity)": {
    title: "Popular right now",
    lede: "You're browsing as a guest, so these are the items most people bought.",
  },
  "Registered User (Home Feed)": {
    title: "Picked for you",
    lede: "Based on what this shopper bought before, and what shoppers with similar taste bought.",
  },
  "Cold Start User + Active Item": {
    title: "You may also like",
    lede: "Items that look and read like the one you're viewing.",
  },
  "Registered User + Active Item": {
    title: "You may also like",
    lede: "A mix of this shopper's taste and items similar to the one you're viewing.",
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
