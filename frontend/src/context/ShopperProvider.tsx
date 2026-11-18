import { type ReactNode, useEffect, useState } from "react";

import { ShopperContext } from "./shopper";

// The key under which the browser remembers the shopper between visits
const STORAGE_KEY = "selvedge.shopper";

/** Read the saved shopper. Storage can be blocked (private mode), so failures mean "guest". */
function readSavedShopper(): string | undefined {
  try {
    return localStorage.getItem(STORAGE_KEY) ?? undefined;
  } catch {
    return undefined;
  }
}

function saveShopper(userId: string | undefined): void {
  try {
    if (userId) localStorage.setItem(STORAGE_KEY, userId);
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Not saved: the choice still works until the tab is closed
  }
}

/**
 * Owns the "who is shopping" state and shares it with every component inside it.
 * It starts from what the browser saved last time, and saves every change.
 */
export function ShopperProvider({ children }: { children: ReactNode }) {
  // A function in useState runs only on the first render: read the storage once, not on every render
  const [userId, setUserId] = useState<string | undefined>(readSavedShopper);

  useEffect(() => {
    saveShopper(userId);
  }, [userId]);

  return <ShopperContext.Provider value={{ userId, setUserId }}>{children}</ShopperContext.Provider>;
}
