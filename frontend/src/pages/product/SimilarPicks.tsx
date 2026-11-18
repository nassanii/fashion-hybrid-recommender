import { fetchRecommendations } from "../../api/recommendations";
import { ProductShelf } from "../../components/ProductShelf/ProductShelf";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { useAsync } from "../../hooks/useAsync";

const PICKS_COUNT = 10;

interface SimilarPicksProps {
  /** The product being viewed */
  itemId: string;
}

/**
 * "You may also like": the recommender's picks for the product being viewed (item-to-item scenario).
 * Its own [itemId] deps: without them, opening another product would keep the old product's picks.
 */
export function SimilarPicks({ itemId }: SimilarPicksProps) {
  const picks = useAsync(
    (signal) => fetchRecommendations({ currentItemId: itemId, topK: PICKS_COUNT }, signal),
    [itemId],
  );

  return (
    <section className="product-page__picks" aria-labelledby="similar-title">
      <header className="section-header section-header--with-arrows">
        <div>
          <h2 id="similar-title" className="section-title">
            You may also like
          </h2>
          <p className="section-lede">Items that look and read like the one you're viewing.</p>
        </div>
      </header>

      {picks.error ? (
        <StatusMessage
          title="Picks didn't load."
          detail={`${picks.error.message} Start the backend, then try again.`}
          onRetry={picks.retry}
        />
      ) : picks.data ? (
        <ProductShelf products={picks.data.results} label="You may also like" />
      ) : (
        <StatusMessage title="Loading picks…" />
      )}
    </section>
  );
}
