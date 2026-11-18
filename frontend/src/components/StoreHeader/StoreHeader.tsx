import { Link } from "react-router";

import { ShopperMenu } from "./ShopperMenu";
import "./StoreHeader.css";

/**
 * Top bar, always visible: store name, links to the home sections, and who is shopping.
 * <Link> changes the address without reloading the store (lesson 3).
 */
export function StoreHeader() {
  return (
    <header className="store-header">
      <div className="store-header__bar page-column">
        <Link className="store-header__name" to="/">
          Selvedge
        </Link>
        <nav className="store-header__nav" aria-label="Sections">
          <Link to="/#picks">Picks</Link>
          <Link to="/#catalog">Catalog</Link>
        </nav>
        <ShopperMenu />
      </div>
    </header>
  );
}
