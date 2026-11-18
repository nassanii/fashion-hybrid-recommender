import { fetchRecommendations } from "../../api/recommendations";
import { ProductShelf } from "../../components/ProductShelf/ProductShelf";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { useShopper } from "../../context/shopper";
import { useAsync } from "../../hooks/useAsync";
import { picksCopy } from "../../lib/scenarios";

const PICKS_COUNT = 10;

interface SimilarPicksProps {
  /** The product being viewed */
  itemId: string;
}

/**
 * "You may also like": picks for the product being viewed.
 * A guest gets items similar to it; a known shopper gets a mix of their taste and similar items.
 * The shopper comes from ShopperContext, so ProductPage doesn't need to pass it down.
 * [itemId, userId]: a new product or a new shopper fetches new picks.
 */
export function SimilarPicks({ itemId }: SimilarPicksProps) {
  const { userId } = useShopper();
  const picks = useAsync(
    (signal) => fetchRecommendations({ currentItemId: itemId, userId, topK: PICKS_COUNT }, signal),
    [itemId, userId],
  );

  const scenario = picks.loading ? undefined : picks.data?.metadata.scenario;
  const copy = picksCopy(scenario, { hasShopper: userId !== undefined, hasItem: true });

  return (
    <section className="product-page__picks" aria-labelledby="similar-title">
      <header className="section-header section-header--with-arrows">
        <div>
          <h2 id="similar-title" className="section-title">
            {copy.title}
          </h2>
          <p className="section-lede">{copy.lede}</p>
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
