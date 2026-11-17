import type { Product } from "../../api/types";
import { ProductTile } from "../ProductTile/ProductTile";
import "./ProductShelf.css";

interface ProductShelfProps {
  products: Product[];
  /** Read by screen readers, e.g. "Popular right now" */
  label: string;
}

/** A single row of products that scrolls sideways. Used for every set of picks. */
export function ProductShelf({ products, label }: ProductShelfProps) {
  return (
    <ul className="product-shelf" aria-label={label}>
      {products.map((product) => (
        <li key={product.item_id} className="product-shelf__item">
          <ProductTile product={product} />
        </li>
      ))}
    </ul>
  );
}
