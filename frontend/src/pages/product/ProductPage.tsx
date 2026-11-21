import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router";

import { ApiError } from "../../api/client";
import { trackInteraction } from "../../api/interactions";
import { fetchProduct } from "../../api/products";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { useShopper } from "../../context/shopper";
import { useAsync } from "../../hooks/useAsync";
import { SESSION_ID } from "../../lib/session";
import { NotFoundPage } from "../not-found/NotFoundPage";
import { ProductActions } from "./ProductActions";
import { ProductDetails } from "./ProductDetails";
import "./ProductPage.css";
import { SimilarPicks } from "./SimilarPicks";

/**
 * /product/:id
 * The product comes from the address (useParams), so a shared link or a refresh shows the same product.
 * [id] in the deps: clicking another product reuses this same component, only id changes (lesson 3).
 */
export function ProductPage() {
  const { id = "" } = useParams();
  const { userId } = useShopper();
  const product = useAsync((signal) => fetchProduct(id, signal), [id]);
  const loadedId = product.data?.item_id === id ? id : undefined;

  // Bumped after a purchase so SimilarPicks fetches again
  const [picksVersion, setPicksVersion] = useState(0);

  // One view per product opened, sent once the product exists.
  // The ref stops a second send for the same product: StrictMode runs effects twice in development,
  // and switching shopper on this page is not a new view.
  const lastViewed = useRef<string>(undefined);
  useEffect(() => {
    if (!loadedId || lastViewed.current === loadedId) return;
    lastViewed.current = loadedId;
    trackInteraction({ user_id: userId, session_id: SESSION_ID, item_id: loadedId, event_type: "view" });
    // userId is read, not watched: a new shopper on the same product is not a new view
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadedId]);

  if (product.error instanceof ApiError && product.error.status === 404) {
    return (
      <NotFoundPage
        title="This product isn't in the store."
        detail="It may have no photo or price, so the store doesn't show it. Browse the catalog for something similar."
      />
    );
  }

  return (
    <main className="product-page page-column">
      <Link className="product-page__back" to="/">
        Back to the store
      </Link>

      {product.error ? (
        <StatusMessage
          title="This product didn't load."
          detail={`${product.error.message} Start the backend, then try again.`}
          onRetry={product.retry}
        />
      ) : product.data && loadedId ? (
        <ProductDetails product={product.data}>
          <ProductActions
            key={loadedId}
            itemId={loadedId}
            onRecorded={(event) => {
              if (event === "purchase") setPicksVersion((n) => n + 1);
            }}
          />
        </ProductDetails>
      ) : (
        <StatusMessage title="Loading the product…" />
      )}

      <SimilarPicks itemId={id} refreshKey={picksVersion} />
    </main>
  );
}
