const priceFormat = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const countFormat = new Intl.NumberFormat("en-US");

export function formatPrice(amount: number): string {
  return priceFormat.format(amount);
}

export function formatCount(count: number): string {
  return countFormat.format(count);
}

// The data cleaning step (T-05) groups products without a brand under this name
const UNKNOWN_BRAND = "Generic / Unknown";

export function displayBrand(brand: string): string {
  return brand === UNKNOWN_BRAND ? "Unbranded" : brand;
}
