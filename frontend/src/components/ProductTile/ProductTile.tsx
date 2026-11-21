import type { ReactNode } from "react";
import { Link } from "react-router";

import type { Product } from "../../api/types";
import { displayBrand } from "../../lib/format";
import { Price } from "../Price/Price";
import { ProductImage } from "../ProductImage/ProductImage";
import "./ProductTile.css";

interface ProductTileProps {
  product: Product;
  /** Extra line under the title, e.g. the hang tag of a recommended item */
  children?: ReactNode;
}

/**
 * One product in a grid or a shelf: photo, then brand and price on one line, then the title.
 * The whole tile is a <Link> to the product page (no reload).
 */
export function ProductTile({ product, children }: ProductTileProps) {
  return (
    <Link className="product-tile" to={`/product/${product.item_id}`}>
      <ProductImage key={product.image_url} src={product.image_url} brand={product.brand} alt={product.title} />
      <div className="product-tile__meta">
        <p className="product-tile__brand">{displayBrand(product.brand)}</p>
        <Price className="product-tile__price" amount={product.price} estimated={product.price_is_estimated} />
      </div>
      <h3 className="product-tile__title">{product.title}</h3>
      {children}
    </Link>
  );
}
