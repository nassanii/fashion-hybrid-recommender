import { apiGet } from "./client";
import type { SampleUser } from "./types";

/** GET /users/sample: demo shoppers the recommender knows best, most orders first. */
export function fetchSampleUsers(limit: number, signal?: AbortSignal): Promise<SampleUser[]> {
  return apiGet<SampleUser[]>("/users/sample", { limit }, signal);
}
