import { formatPrice } from "../../lib/format";

interface PriceProps {
  amount: number;
  estimated: boolean;
  className?: string;
}

/**
 * A price. Generated prices (about 90% of the catalog) are marked with "~",
 * explained by a tooltip for mouse users and by hidden text for screen readers.
 */
export function Price({ amount, estimated, className }: PriceProps) {
  if (!estimated) {
    return <span className={className}>{formatPrice(amount)}</span>;
  }

  return (
    <span className={className} title="Estimated price">
      <span aria-hidden="true">~</span>
      {formatPrice(amount)}
      <span className="visually-hidden"> (estimated)</span>
    </span>
  );
}
