// The only place that talks HTTP. Every endpoint function goes through apiGet.

// Baked in at build time. In Docker it is "/api/v1": relative, so the browser calls the same
// origin as the page and Caddy forwards it to the API (no CORS). Locally it falls back to :8000.
export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

/** An API call that failed. status is null when the server could not be reached at all. */
export class ApiError extends Error {
  readonly status: number | null;

  constructor(message: string, status: number | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type QueryValue = string | number | undefined;

/**
 * GET an API path and return the parsed JSON.
 * Query values that are undefined or empty are left out of the URL.
 */
export async function apiGet<T>(
  path: string,
  query: Record<string, QueryValue> = {},
  signal?: AbortSignal,
): Promise<T> {
  const url = new URL(API_URL + path, window.location.origin);
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== "") {
      url.searchParams.set(key, String(value));
    }
  }

  return send<T>(url, { signal });
}

/**
 * POST a JSON body to an API path and return the parsed JSON answer.
 * The JSON content type makes the browser ask the API first (CORS preflight, an OPTIONS request).
 */
export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  return send<T>(new URL(API_URL + path, window.location.origin), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

async function send<T>(url: URL, init: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch (error) {
    // A cancelled request is not a failure: let the caller ignore it
    if (init.signal?.aborted) throw error;
    throw new ApiError(`The store's API at ${API_URL} is not responding.`, null);
  }

  if (!response.ok) {
    throw new ApiError(await readErrorDetail(response), response.status);
  }
  return (await response.json()) as T;
}

/** FastAPI puts the reason in {"detail": "..."}; fall back to the status text. */
async function readErrorDetail(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string") {
      return body.detail;
    }
  } catch {
    // Body was not JSON
  }
  return `The API answered ${response.status} ${response.statusText}.`;
}
