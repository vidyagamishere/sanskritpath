import type { EmailOtpType, Session } from "@supabase/supabase-js";
import { initialHref } from "@/lib/initial-url";
import { supabase } from "@/lib/supabase";

export const AUTH_CALLBACK_PATH = "/auth/callback";

export function authRedirectTo(origin: string = typeof window !== "undefined" ? window.location.origin : ""): string {
  return `${origin}${AUTH_CALLBACK_PATH}`;
}

export type AuthParams = {
  code: string | null;
  tokenHash: string | null;
  type: string | null;
  accessToken: string | null;
  refreshToken: string | null;
  error: string | null;
  errorDescription: string | null;
};

export function parseAuthParams(href: string = initialHref): AuthParams {
  let url: URL;
  try {
    url = new URL(href, "http://localhost");
  } catch {
    return emptyParams();
  }
  const search = url.searchParams;
  const hash = new URLSearchParams(url.hash.startsWith("#") ? url.hash.slice(1) : url.hash);
  const pick = (key: string) => search.get(key) || hash.get(key);
  const error = pick("error") || pick("error_code");
  const errorDescription = pick("error_description") || pick("error_code");
  return {
    code: pick("code"),
    tokenHash: pick("token_hash"),
    type: pick("type"),
    accessToken: pick("access_token"),
    refreshToken: pick("refresh_token"),
    error,
    errorDescription: errorDescription ? decodeURIComponent(errorDescription.replace(/\+/g, " ")) : error,
  };
}

export function urlHasAuthParams(href: string = initialHref): boolean {
  const params = parseAuthParams(href);
  return Boolean(params.code || params.tokenHash || params.accessToken || params.error);
}

function emptyParams(): AuthParams {
  return {
    code: null,
    tokenHash: null,
    type: null,
    accessToken: null,
    refreshToken: null,
    error: null,
    errorDescription: null,
  };
}

export async function consumeAuthRedirect(href: string = initialHref): Promise<{ session: Session | null; error: string | null }> {
  if (!supabase) return { session: null, error: "Supabase is not configured." };
  const params = parseAuthParams(href);
  if (params.error) {
    return { session: null, error: params.errorDescription || params.error };
  }

  const existing = await supabase.auth.getSession();
  if (existing.data.session) {
    return { session: existing.data.session, error: null };
  }

  if (params.accessToken && params.refreshToken) {
    const { data, error } = await supabase.auth.setSession({
      access_token: params.accessToken,
      refresh_token: params.refreshToken,
    });
    return { session: data.session, error: error?.message || (data.session ? null : "Could not start a session from this link.") };
  }

  if (params.code) {
    const { data, error } = await supabase.auth.exchangeCodeForSession(params.code);
    return { session: data.session, error: error?.message || (data.session ? null : "Could not exchange this confirmation code.") };
  }

  if (params.tokenHash) {
    const otpType = (params.type || "signup") as EmailOtpType;
    const { data, error } = await supabase.auth.verifyOtp({ token_hash: params.tokenHash, type: otpType });
    return { session: data.session, error: error?.message || (data.session ? null : "Could not verify this email link.") };
  }

  return { session: existing.data.session, error: null };
}
