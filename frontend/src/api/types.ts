// Shapes of the API responses. Each one mirrors a Pydantic schema in backend/app/schemas.

/** ProductSchema */
export interface Product {
  item_id: string;
  title: string;
  brand: string;
  price: number;
  /** True when the source data had no real price and one was generated */
  price_is_estimated: boolean;
  /** Empty string when the product has no photo */
  image_url: string;
}

/** ProductListResponseSchema */
export interface ProductPage {
  items: Product[];
  total: number;
  limit: number;
  offset: number;
}

/** RecommendedItemSchema: a product plus the scores that picked it (each 0 to 1) */
export interface RecommendedProduct extends Product {
  hybrid_score: number;
  cf_score: number;
  cb_score: number;
  pop_score: number;
  /** "similar": anchored on the product being viewed; "for_you": the shopper's taste */
  section: "similar" | "for_you";
}

/** The mix of the three signals for a scenario (they add up to 1) */
export interface SignalWeights {
  alpha_cf: number;
  beta_cb: number;
  gamma_pop: number;
}

/** RecommendationMetadataSchema: how the last set of picks was made */
export interface RecommendationMetadata {
  scenario: string;
  weights: SignalWeights;
  candidates_evaluated: number;
  latency_ms: number;
}

/** SampleUserSchema: a demo shopper for the "Shopping as" menu */
export interface SampleUser {
  user_id: string;
  /** Purchases/reviews this user has in the training data */
  interactions_count: number;
}

/** RecommendationResponseSchema */
export interface RecommendationResponse {
  results: RecommendedProduct[];
  metadata: RecommendationMetadata;
}

/** Matches EventType in backend/app/schemas/interaction_schemas.py */
export type EventType = "view" | "add_to_cart" | "purchase";

/** Matches InteractionCreateSchema: what the store sends when the shopper does something */
export interface InteractionCreate {
  user_id?: string;
  session_id: string;
  item_id: string;
  event_type: EventType;
}

/** Matches InteractionReadSchema: the saved row */
export interface Interaction {
  id: number;
  user_id: string | null;
  session_id: string;
  item_id: string;
  event_type: EventType;
  created_at: string;
}
