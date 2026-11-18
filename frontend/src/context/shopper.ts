import { createContext, useContext } from "react";

export interface ShopperContextValue {
  /** The selected demo shopper, or undefined for a guest */
  userId: string | undefined;
  /** Switch shopper; undefined goes back to guest */
  setUserId: (userId: string | undefined) => void;
}

/** Shared "who is shopping" for the whole app. The value is provided by <ShopperProvider>. */
export const ShopperContext = createContext<ShopperContextValue | null>(null);

/**
 * Read who is shopping from any component, at any depth, without passing props down.
 * (.NET equivalent: injecting a scoped service into the component that needs it)
 */
export function useShopper(): ShopperContextValue {
  const value = useContext(ShopperContext);
  if (!value) {
    throw new Error("useShopper must be used inside <ShopperProvider>");
  }
  return value;
}
