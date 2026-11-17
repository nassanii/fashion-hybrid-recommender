import { apiGet } from "./client";
import type { RecommendationResponse } from "./types";

/** Every field is optional: leaving all of them out is the guest (cold start) case. */
export interface RecommendationQuery {
  userId?: string;
  currentItemId?: string;
  sessionId?: string;
  topK?: number;
}

/** GET /recommendations: the picks, plus metadata about how they were made. */
export function fetchRecommendations(
  query: RecommendationQuery,
  signal?: AbortSignal,
): Promise<RecommendationResponse> {
  return apiGet<RecommendationResponse>(
    "/recommendations",
    {
      user_id: query.userId,
      current_item_id: query.currentItemId,
      session_id: query.sessionId,
      top_k: query.topK,
    },
    signal,
  );
}
