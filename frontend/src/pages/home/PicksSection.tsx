import type { RecommendationResponse } from "../../api/types";
import { ProductShelf } from "../../components/ProductShelf/ProductShelf";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import type { AsyncResult } from "../../hooks/useAsync";

interface PicksSectionProps {
  picks: AsyncResult<RecommendationResponse>;
}

/**
 * The recommender's picks for whoever is shopping.
 * A guest gets the cold start scenario (most bought items). Known shoppers arrive with T-17.
 */
export function PicksSection({ picks }: PicksSectionProps) {
  return (
    <section id="picks" className="home-section" aria-labelledby="picks-title">
      <header className="home-section__header home-section__header--with-arrows">
        <div>
          <h2 id="picks-title" className="section-title">
            Popular right now
          </h2>
          <p className="section-lede">You're browsing as a guest, so these are the items most people bought.</p>
        </div>
      </header>

      {picks.error ? (
        <StatusMessage
          title="Picks didn't load."
          detail={`${picks.error.message} Start the backend, then try again.`}
          onRetry={picks.retry}
        />
      ) : picks.data ? (
        <ProductShelf products={picks.data.results} label="Popular right now" />
      ) : (
        <StatusMessage title="Loading picks…" />
      )}
    </section>
  );
}
