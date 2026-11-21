import { useEffect, useRef } from "react";
import { Link, useSearchParams } from "react-router";

import { fetchProductPage } from "../../api/products";
import { Pager } from "../../components/Pager/Pager";
import { ProductGrid } from "../../components/ProductGrid/ProductGrid";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { useAsync } from "../../hooks/useAsync";
import { formatCount } from "../../lib/format";

/**
 * Reads the catalog page from the address: "?page=5" → 4 (pages start at 0 in code, at 1 for people).
 * A missing or broken value means the first page.
 */
function readPage(searchParams: URLSearchParams): number {
  const value = Number(searchParams.get("page"));
  return Number.isInteger(value) && value >= 1 ? value - 1 : 0;
}

/**
 * The whole catalog, one page at a time. Plain products: these are not picks.
 * The page number lives in the address (?page=5), not in useState: going to a product and
 * pressing Back returns to the same page, and the link can be shared (lesson 3).
 */
export function CatalogSection() {
  const [searchParams, setSearchParams] = useSearchParams();
  const page = readPage(searchParams);
  const catalog = useAsync((signal) => fetchProductPage(page, signal), [page]);
  const sectionRef = useRef<HTMLElement>(null);

  // Opened on a later page (Back from a product, a refresh, a shared link): show the catalog, not the hero
  useEffect(() => {
    if (page > 0) sectionRef.current?.scrollIntoView({ block: "start" });
    // Only when the section first appears
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const changePage = (next: number) => {
    // Changing the address is what changes the page: the URL is the state
    setSearchParams(next === 0 ? {} : { page: String(next + 1) });
    // Bring the top of the catalog back into view, not the top of the whole page
    sectionRef.current?.scrollIntoView({ block: "start" });
  };

  const pageCount = catalog.data ? Math.ceil(catalog.data.total / catalog.data.limit) : 0;
  const isPastTheEnd = catalog.data !== undefined && catalog.data.items.length === 0 && page > 0;

  return (
    <section ref={sectionRef} id="catalog" className="home-section" aria-labelledby="catalog-title">
      <header className="section-header">
        <h2 id="catalog-title" className="section-title">
          The catalog
        </h2>
        {catalog.data && <p className="home-section__count">{formatCount(catalog.data.total)} products</p>}
      </header>

      {catalog.error ? (
        <StatusMessage
          title="The catalog didn't load."
          detail={`${catalog.error.message} Start the backend, then try again.`}
          onRetry={catalog.retry}
        />
      ) : isPastTheEnd ? (
        <div className="status-message" role="status">
          <p className="status-message__title">There is no page {formatCount(page + 1)}.</p>
          <p className="status-message__detail">
            The catalog has {formatCount(pageCount)} pages. <Link to="/#catalog">Go to the first page</Link>.
          </p>
        </div>
      ) : catalog.data ? (
        <div aria-busy={catalog.loading}>
          <ProductGrid products={catalog.data.items} label={`Catalog, page ${page + 1}`} />
          <Pager page={page} pageCount={pageCount} onChange={changePage} disabled={catalog.loading} />
        </div>
      ) : (
        <StatusMessage title="Loading the catalog…" />
      )}
    </section>
  );
}
