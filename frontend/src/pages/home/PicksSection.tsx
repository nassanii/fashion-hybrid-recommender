import type { RecommendationResponse } from "../../api/types";
import { ProductShelf } from "../../components/ProductShelf/ProductShelf";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { WhyPanel } from "../../components/WhyPanel/WhyPanel";
import type { AsyncResult } from "../../hooks/useAsync";
import { picksCopy } from "../../lib/scenarios";

interface PicksSectionProps {
  picks: AsyncResult<RecommendationResponse>;
  /** Whether a demo shopper is selected (used for the heading while the picks load) */
  hasShopper: boolean;
}

/**
 * The recommender's picks for whoever is shopping:
 * a guest gets the most bought items, a known shopper gets personal picks.
 * The heading follows the scenario the API actually used.
 */
export function PicksSection({ picks, hasShopper }: PicksSectionProps) {
  // While new picks load, the old ones are still in picks.data: describe what was asked for instead
  const scenario = picks.loading ? undefined : picks.data?.metadata.scenario;
  const copy = picksCopy(scenario, { hasShopper, hasItem: false });

  return (
    <section id="picks" className="home-section" aria-labelledby="picks-title">
      <header className="section-header section-header--with-arrows">
        <div>
          <h2 id="picks-title" className="section-title">
            {copy.title}
          </h2>
          <p className="section-lede">{copy.lede}</p>
          <WhyPanel metadata={picks.data?.metadata} why={copy.why} />
        </div>
      </header>

      {picks.error ? (
        <StatusMessage
          title="Picks didn't load."
          detail={`${picks.error.message} Start the backend, then try again.`}
          onRetry={picks.retry}
        />
      ) : picks.data ? (
        <div aria-busy={picks.loading}>
          <ProductShelf products={picks.data.results} label={copy.title} />
        </div>
      ) : (
        <StatusMessage title="Loading picks…" />
      )}
    </section>
  );
}
