import { formatCount } from "../../lib/format";
import "./Pager.css";

interface PagerProps {
  /** Current page, starting at 0 */
  page: number;
  pageCount: number;
  onChange: (page: number) => void;
  disabled?: boolean;
}

/** Previous / Next paging. Shows pages to people starting at 1. */
export function Pager({ page, pageCount, onChange, disabled = false }: PagerProps) {
  return (
    <nav className="pager" aria-label="Catalog pages">
      <button className="button" type="button" disabled={disabled || page === 0} onClick={() => onChange(page - 1)}>
        Previous
      </button>
      <p className="pager__status" aria-live="polite">
        Page {formatCount(page + 1)} of {formatCount(pageCount)}
      </p>
      <button
        className="button"
        type="button"
        disabled={disabled || page >= pageCount - 1}
        onClick={() => onChange(page + 1)}
      >
        Next
      </button>
    </nav>
  );
}
