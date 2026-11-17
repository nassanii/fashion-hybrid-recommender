import type { Product } from "../../api/types";
import { displayBrand } from "../../lib/format";
import { Price } from "../Price/Price";
import { ProductImage } from "../ProductImage/ProductImage";
import "./ProductTile.css";

interface ProductTileProps {
  product: Product;
}

/** One product in a grid or a shelf: photo, then brand and price on one line, then the title. */
export function ProductTile({ product }: ProductTileProps) {
  return (
    <article className="product-tile">
      <ProductImage key={product.image_url} src={product.image_url} brand={product.brand} alt={product.title} />
      <div className="product-tile__meta">
        <p className="product-tile__brand">{displayBrand(product.brand)}</p>
        <Price className="product-tile__price" amount={product.price} estimated={product.price_is_estimated} />
      </div>
      <h3 className="product-tile__title">{product.title}</h3>
    </article>
  );
}
