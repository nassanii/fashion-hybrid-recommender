import { apiPost } from "./client";
import type { Interaction, InteractionCreate } from "./types";

/** POST /interactions: save one thing the shopper did. Throws ApiError if it was not saved. */
export function recordInteraction(interaction: InteractionCreate): Promise<Interaction> {
  return apiPost<Interaction>("/interactions", interaction);
}

/**
 * Fire and forget: send it, and never let a failure reach the page.
 * For events the shopper didn't ask for (a view), so there is nothing to show if it fails.
 */
export function trackInteraction(interaction: InteractionCreate): void {
  recordInteraction(interaction).catch((error: unknown) => {
    console.warn("Interaction not recorded:", error);
  });
}
