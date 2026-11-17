import { apiGet } from "./client";
import type { ProductPage } from "./types";

export const CATALOG_PAGE_SIZE = 20;

/** GET /products: one page of the catalog. page starts at 0. */
export function fetchProductPage(page: number, signal?: AbortSignal): Promise<ProductPage> {
  return apiGet<ProductPage>(
    "/products",
    { limit: CATALOG_PAGE_SIZE, offset: page * CATALOG_PAGE_SIZE },
    signal,
  );
}
