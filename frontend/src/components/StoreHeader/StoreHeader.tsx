import "./StoreHeader.css";

/**
 * Top bar, always visible: store name, links to the home sections, and who is shopping.
 * The shopper menu only has "Guest" for now; the demo shoppers arrive with T-17.
 */
export function StoreHeader() {
  return (
    <header className="store-header">
      <div className="store-header__bar page-column">
        <a className="store-header__name" href="/">
          Selvedge
        </a>
        <nav className="store-header__nav" aria-label="Sections">
          <a href="#picks">Picks</a>
          <a href="#catalog">Catalog</a>
        </nav>
        <label className="store-header__shopper">
          <span className="store-header__shopper-label">Shopping as</span>
          <select className="store-header__shopper-select" defaultValue="guest">
            <option value="guest">Guest</option>
          </select>
        </label>
      </div>
    </header>
  );
}
