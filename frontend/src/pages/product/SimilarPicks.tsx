import { fetchRecommendations } from "../../api/recommendations";
import type { RecommendedProduct } from "../../api/types";
import { ProductShelf } from "../../components/ProductShelf/ProductShelf";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { WhyPanel } from "../../components/WhyPanel/WhyPanel";
import { useShopper } from "../../context/shopper";
import { useAsync } from "../../hooks/useAsync";
import { picksCopy } from "../../lib/scenarios";
import { SESSION_ID } from "../../lib/session";

const PICKS_COUNT = 10;

interface SimilarPicksProps {
  /** The product being viewed */
  itemId: string;
  /** Changes after a purchase, to fetch the picks again */
  refreshKey: number;
}

/**
 * "You may also like": picks for the product being viewed.
 * A guest gets items similar to it; a known shopper gets a mix of their taste and similar items.
 * The shopper comes from ShopperContext, so ProductPage doesn't need to pass it down.
 * [itemId, userId, refreshKey]: a new product, a new shopper or a purchase fetches new picks.
 */
export function SimilarPicks({ itemId, refreshKey }: SimilarPicksProps) {
  const { userId } = useShopper();
  const picks = useAsync(
    (signal) =>
      fetchRecommendations({ currentItemId: itemId, userId, sessionId: SESSION_ID, topK: PICKS_COUNT }, signal),
    [itemId, userId, refreshKey],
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
          {splitBySection(picks.data.results).map((group) => (
            <div key={group.section} className="product-page__shelf">
              {group.heading && <h3 className="product-page__shelf-title">{group.heading}</h3>}
              <ProductShelf products={group.products} label={group.heading ?? copy.title} />
            </div>
          ))}
        </div>
      ) : (
        <StatusMessage title="Loading picks…" />
      )}
    </section>
  );
}

const SECTION_HEADINGS: Record<RecommendedProduct["section"], string> = {
  similar: "Similar to this item",
  for_you: "Picked for your taste",
};

/**
 * A known shopper on a product page gets two rows (similar, then for you).
 * Every other case is one row, shown without a sub-heading.
 */
function splitBySection(products: RecommendedProduct[]) {
  const similar = products.filter((p) => p.section === "similar");
  if (similar.length === 0) return [{ section: "all", heading: undefined, products }];
  return (["similar", "for_you"] as const)
    .map((section) => ({
      section,
      heading: SECTION_HEADINGS[section],
      products: products.filter((p) => p.section === section),
    }))
    .filter((group) => group.products.length > 0);
}
