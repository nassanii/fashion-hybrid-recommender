import type { RecommendedProduct } from "../../api/types";
import { percent, SIGNALS } from "../../lib/signals";
import "./HangTag.css";

interface HangTagProps {
  product: RecommendedProduct;
}

/**
 * The little tag hanging under a recommended tile: one bar per signal, showing why this item was picked.
 * Screen readers get the numbers as one sentence instead of three drawings.
 */
export function HangTag({ product }: HangTagProps) {
  const spoken = SIGNALS.map((s) => `${s.label} ${percent(product[s.scoreKey])}`).join(", ");

  return (
    <div className="hang-tag">
      <span className="visually-hidden">Why it's here: {spoken}.</span>
      <ul className="hang-tag__bars" aria-hidden="true">
        {SIGNALS.map((signal) => (
          <li key={signal.tone} className={`hang-tag__row hang-tag__row--${signal.tone}`}>
            <span className="hang-tag__label">{signal.label}</span>
            <span className="hang-tag__track">
              <span className="hang-tag__fill" style={{ width: percent(product[signal.scoreKey]) }} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
