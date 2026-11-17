import { useState } from "react";

import { displayBrand } from "../../lib/format";
import "./ProductImage.css";

interface ProductImageProps {
  src: string;
  brand: string;
  alt: string;
}

/**
 * The product photo, or the brand name when there is no photo.
 * About 29% of products have no image URL, and some old Amazon URLs no longer load (onError).
 * Give it key={src} where the same component can receive a new product, so a failure is not carried over.
 */
export function ProductImage({ src, brand, alt }: ProductImageProps) {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return (
      <div className="product-image product-image--missing" role="img" aria-label={alt}>
        <span className="product-image__brand">{displayBrand(brand)}</span>
      </div>
    );
  }

  return (
    <div className="product-image">
      <img src={src} alt={alt} loading="lazy" decoding="async" onError={() => setFailed(true)} />
    </div>
  );
}
