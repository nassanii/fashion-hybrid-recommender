// The key under which this tab remembers its session
const STORAGE_KEY = "selvedge.session";

/**
 * A random UUID v4. crypto.randomUUID only exists in secure contexts (HTTPS or localhost),
 * so over plain http://IP it is undefined; crypto.getRandomValues works everywhere.
 */
function newUuid(): string {
  if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40; // version 4
  bytes[8] = (bytes[8] & 0x3f) | 0x80; // RFC 4122 variant
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

/**
 * One id per browser session: kept across refreshes, new for a new tab or after the browser closes
 * (sessionStorage, not localStorage). Products seen in this session are not recommended again.
 */
function readOrCreateSessionId(): string {
  try {
    const saved = sessionStorage.getItem(STORAGE_KEY);
    if (saved) return saved;
    const created = newUuid();
    sessionStorage.setItem(STORAGE_KEY, created);
    return created;
  } catch {
    // Storage blocked (private mode): a new id per page load still works
    return newUuid();
  }
}

/** Read once when the app loads; the same value for the whole visit. */
export const SESSION_ID = readOrCreateSessionId();
