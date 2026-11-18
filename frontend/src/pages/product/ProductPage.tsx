import { Link, useParams } from "react-router";

import { ApiError } from "../../api/client";
import { fetchProduct } from "../../api/products";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { useAsync } from "../../hooks/useAsync";
import { NotFoundPage } from "../not-found/NotFoundPage";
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
  const product = useAsync((signal) => fetchProduct(id, signal), [id]);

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
      ) : product.data && product.data.item_id === id ? (
        <ProductDetails product={product.data} />
      ) : (
        <StatusMessage title="Loading the product…" />
      )}

      <SimilarPicks itemId={id} />
    </main>
  );
}
