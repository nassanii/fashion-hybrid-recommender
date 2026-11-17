import type { Product } from "../../api/types";
import { ProductTile } from "../ProductTile/ProductTile";
import "./ProductGrid.css";

interface ProductGridProps {
  products: Product[];
  label: string;
}

/** Products in rows that wrap: 2 columns on a phone, up to 5 on a wide screen. */
export function ProductGrid({ products, label }: ProductGridProps) {
  return (
    <ul className="product-grid" aria-label={label}>
      {products.map((product) => (
        <li key={product.item_id}>
          <ProductTile product={product} />
        </li>
      ))}
    </ul>
  );
}
