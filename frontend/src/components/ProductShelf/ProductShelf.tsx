import { useRef } from "react";

import type { Product } from "../../api/types";
import { ProductTile } from "../ProductTile/ProductTile";
import "./ProductShelf.css";

interface ProductShelfProps {
  products: Product[];
  /** Read by screen readers, e.g. "Popular right now" */
  label: string;
}

/**
 * A single row of products that scrolls sideways. Used for every set of picks.
 * Touch screens swipe; mouse users also get Previous / Next buttons.
 */
export function ProductShelf({ products, label }: ProductShelfProps) {
  const listRef = useRef<HTMLUListElement>(null);

  const scrollByPage = (direction: 1 | -1) => {
    const list = listRef.current;
    if (!list) return;
    list.scrollBy({ left: direction * list.clientWidth * 0.9, behavior: "smooth" });
  };

  return (
    <div className="product-shelf">
      <div className="product-shelf__controls">
        <button className="product-shelf__arrow" type="button" onClick={() => scrollByPage(-1)} aria-label={`Previous ${label}`}>
          <Chevron direction="left" />
        </button>
        <button className="product-shelf__arrow" type="button" onClick={() => scrollByPage(1)} aria-label={`Next ${label}`}>
          <Chevron direction="right" />
        </button>
      </div>
      <ul ref={listRef} className="product-shelf__list" aria-label={label}>
        {products.map((product) => (
          <li key={product.item_id} className="product-shelf__item">
            <ProductTile product={product} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function Chevron({ direction }: { direction: "left" | "right" }) {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
      <path
        d={direction === "left" ? "M10 3 5 8l5 5" : "M6 3l5 5-5 5"}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
      />
    </svg>
  );
}
