import type { ReactNode } from "react";

import type { Product } from "../../api/types";
import { Price } from "../../components/Price/Price";
import { ProductImage } from "../../components/ProductImage/ProductImage";
import { displayBrand } from "../../lib/format";

interface ProductDetailsProps {
  product: Product;
  /** Shown under the price: the buy buttons */
  children?: ReactNode;
}

/** The top of the product page: big photo on one side, brand, title and price on the other. */
export function ProductDetails({ product, children }: ProductDetailsProps) {
  return (
    <article className="product-details">
      <div className="product-details__photo">
        <ProductImage key={product.image_url} src={product.image_url} brand={product.brand} alt={product.title} />
      </div>
      <div className="product-details__info">
        <p className="product-details__brand">{displayBrand(product.brand)}</p>
        <h1 className="product-details__title">{product.title}</h1>
        <Price className="product-details__price" amount={product.price} estimated={product.price_is_estimated} />
        {product.price_is_estimated && (
          <p className="product-details__note">
            Estimated price: the source data had no price for this item, so the store generated one.
          </p>
        )}
        {children}
      </div>
    </article>
  );
}
