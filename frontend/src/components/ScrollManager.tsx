import { useEffect } from "react";
import { useLocation, useNavigationType } from "react-router";

/**
 * Without page reloads, the browser keeps the old scroll position when the address changes.
 * - A link to "/#catalog" scrolls to the element with id="catalog".
 * - Any other new page starts at the top.
 * - Back / Forward ("POP") is left alone.
 * Draws nothing.
 */
export function ScrollManager() {
  const { pathname, hash } = useLocation();
  const navigationType = useNavigationType();

  useEffect(() => {
    if (hash) {
      document.getElementById(hash.slice(1))?.scrollIntoView();
    } else if (navigationType !== "POP") {
      window.scrollTo(0, 0);
    }
  }, [pathname, hash, navigationType]);

  return null;
}
