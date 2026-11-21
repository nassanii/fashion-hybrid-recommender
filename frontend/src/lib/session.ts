// The key under which this tab remembers its session
const STORAGE_KEY = "selvedge.session";

/**
 * One id per browser session: kept across refreshes, new for a new tab or after the browser closes
 * (sessionStorage, not localStorage). Products seen in this session are not recommended again.
 */
function readOrCreateSessionId(): string {
  try {
    const saved = sessionStorage.getItem(STORAGE_KEY);
    if (saved) return saved;
    const created = crypto.randomUUID();
    sessionStorage.setItem(STORAGE_KEY, created);
    return created;
  } catch {
    // Storage blocked (private mode): a new id per page load still works
    return crypto.randomUUID();
  }
}

/** Read once when the app loads; the same value for the whole visit. */
export const SESSION_ID = readOrCreateSessionId();
