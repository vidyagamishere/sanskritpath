/** Must be imported before the Supabase client is created so hash tokens are not lost. */
export const initialHref = typeof window !== "undefined" ? window.location.href : "";

const AUTH_CALLBACK_PATH = "/auth/callback";

function pickAuthValue(href: string, key: string): string | null {
  try {
    const url = new URL(href, "http://localhost");
    const search = url.searchParams;
    const hash = new URLSearchParams(url.hash.startsWith("#") ? url.hash.slice(1) : url.hash);
    return search.get(key) || hash.get(key);
  } catch {
    return null;
  }
}

/** True when the URL carries a session, confirmation code, or auth error from Supabase. */
export function hrefHasAuthParams(href: string): boolean {
  return Boolean(
    pickAuthValue(href, "code") ||
      pickAuthValue(href, "token_hash") ||
      pickAuthValue(href, "access_token") ||
      pickAuthValue(href, "error") ||
      pickAuthValue(href, "error_code") ||
      pickAuthValue(href, "error_description"),
  );
}

/**
 * If a confirmation or OAuth redirect landed on `/` (or any non-callback path)
 * with tokens or errors in the query/hash, move them to `/auth/callback` before
 * React or the Supabase client can drop them. Returns the path it wrote, or null.
 */
export function rewriteAuthCallbackPath(href: string = initialHref): string | null {
  if (typeof window === "undefined") return null;
  try {
    const url = new URL(href, window.location.origin);
    if (url.pathname === AUTH_CALLBACK_PATH || url.pathname === "/reset-password") return null;
    if (!hrefHasAuthParams(href)) return null;
    const next = `${AUTH_CALLBACK_PATH}${url.search}${url.hash}`;
    window.history.replaceState(window.history.state, "", next);
    return next;
  } catch {
    return null;
  }
}

rewriteAuthCallbackPath();
