import { useRef, useState } from "react";

import { fetchProductPage } from "../../api/products";
import { Pager } from "../../components/Pager/Pager";
import { ProductGrid } from "../../components/ProductGrid/ProductGrid";
import { StatusMessage } from "../../components/StatusMessage/StatusMessage";
import { useAsync } from "../../hooks/useAsync";
import { formatCount } from "../../lib/format";

/** The whole catalog, one page at a time. Plain products: these are not picks. */
export function CatalogSection() {
  const [page, setPage] = useState(0);
  const catalog = useAsync((signal) => fetchProductPage(page, signal), [page]);
  const sectionRef = useRef<HTMLElement>(null);

  const changePage = (next: number) => {
    setPage(next);
    // Bring the top of the catalog back into view, not the top of the whole page
    sectionRef.current?.scrollIntoView({ block: "start" });
  };

  const pageCount = catalog.data ? Math.ceil(catalog.data.total / catalog.data.limit) : 0;

  return (
    <section ref={sectionRef} id="catalog" className="home-section" aria-labelledby="catalog-title">
      <header className="home-section__header">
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
