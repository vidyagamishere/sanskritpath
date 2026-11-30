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
  errorCode: string | null;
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
  const error = pick("error");
  const errorCode = pick("error_code");
  const rawDescription = pick("error_description");
  return {
    code: pick("code"),
    tokenHash: pick("token_hash"),
    type: pick("type"),
    accessToken: pick("access_token"),
    refreshToken: pick("refresh_token"),
    error,
    errorCode,
    errorDescription: rawDescription ? decodeURIComponent(rawDescription.replace(/\+/g, " ")) : null,
  };
}

export function urlHasAuthParams(href: string = initialHref): boolean {
  const params = parseAuthParams(href);
  return Boolean(
    params.code ||
      params.tokenHash ||
      params.accessToken ||
      params.error ||
      params.errorCode ||
      params.errorDescription,
  );
}

function emptyParams(): AuthParams {
  return {
    code: null,
    tokenHash: null,
    type: null,
    accessToken: null,
    refreshToken: null,
    error: null,
    errorCode: null,
    errorDescription: null,
  };
}

export type AuthCallbackResult = {
  session: Session | null;
  error: string | null;
  expired: boolean;
  emailLikelyConfirmed: boolean;
};

export function describeAuthFailure(params: AuthParams, consumeError: string | null): AuthCallbackResult {
  const blob = `${params.error || ""} ${params.errorCode || ""} ${params.errorDescription || ""} ${consumeError || ""}`.toLowerCase();
  const expired = params.errorCode === "otp_expired" || blob.includes("otp_expired") || (blob.includes("expired") && (blob.includes("link") || blob.includes("otp") || blob.includes("email")));
  const missingVerifier = Boolean(consumeError && /verifier|pkce/i.test(consumeError));
  if (expired) {
    return {
      session: null,
      expired: true,
      emailLikelyConfirmed: false,
      error:
        "This confirmation link is invalid or has expired. If your email is already confirmed, please sign in. If not, open the login page and request a new confirmation email.",
    };
  }
  if (missingVerifier) {
    return {
      session: null,
      expired: false,
      emailLikelyConfirmed: true,
      error: "Your email is confirmed. Please sign in to start learning.",
    };
  }
  if (params.error || params.errorCode || params.errorDescription) {
    return {
      session: null,
      expired: false,
      emailLikelyConfirmed: false,
      error: params.errorDescription || params.errorCode || params.error || "This confirmation link could not be used.",
    };
  }
  return {
    session: null,
    expired: false,
    emailLikelyConfirmed: false,
    error: consumeError || "This confirmation link could not sign you in automatically. If your email is already confirmed, please sign in.",
  };
}

export async function consumeAuthRedirect(href: string = initialHref): Promise<AuthCallbackResult> {
  if (!supabase) return { session: null, error: "Supabase is not configured.", expired: false, emailLikelyConfirmed: false };
  const params = parseAuthParams(href);
  if (params.error || params.errorCode || params.errorDescription) {
    return describeAuthFailure(params, params.errorDescription || params.error);
  }

  const existing = await supabase.auth.getSession();
  if (existing.data.session) {
    return { session: existing.data.session, error: null, expired: false, emailLikelyConfirmed: true };
  }

  if (params.accessToken && params.refreshToken) {
    const { data, error } = await supabase.auth.setSession({
      access_token: params.accessToken,
      refresh_token: params.refreshToken,
    });
    if (data.session) return { session: data.session, error: null, expired: false, emailLikelyConfirmed: true };
    return describeAuthFailure(params, error?.message || "Could not start a session from this link.");
  }

  if (params.code) {
    const { data, error } = await supabase.auth.exchangeCodeForSession(params.code);
    if (data.session) return { session: data.session, error: null, expired: false, emailLikelyConfirmed: true };
    return describeAuthFailure(params, error?.message || "Could not exchange this confirmation code.");
  }

  if (params.tokenHash) {
    const otpType = (params.type || "signup") as EmailOtpType;
    const { data, error } = await supabase.auth.verifyOtp({ token_hash: params.tokenHash, type: otpType });
    if (data.session) return { session: data.session, error: null, expired: false, emailLikelyConfirmed: true };
    return describeAuthFailure(params, error?.message || "Could not verify this email link.");
  }

  return { session: existing.data.session, error: null, expired: false, emailLikelyConfirmed: Boolean(existing.data.session) };
}
