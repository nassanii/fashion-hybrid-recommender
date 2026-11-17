import "./StoreHeader.css";

/**
 * Top bar: the store name and who is shopping.
 * The shopper menu only has "Guest" for now; the demo shoppers arrive with T-17.
 */
export function StoreHeader() {
  return (
    <header className="store-header">
      <div className="store-header__bar page-column">
        <a className="store-header__name" href="/">
          Selvedge
        </a>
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
