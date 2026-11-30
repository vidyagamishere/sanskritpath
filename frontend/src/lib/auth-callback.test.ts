import { describe, expect, it } from "vitest";
import { AUTH_CALLBACK_PATH, authRedirectTo, describeAuthFailure, parseAuthParams, urlHasAuthParams } from "@/lib/auth-callback";
import { hrefHasAuthParams, rewriteAuthCallbackPath } from "@/lib/initial-url";

describe("auth callback parsing", () => {
  it("reads implicit-grant tokens from the hash", () => {
    const params = parseAuthParams(
      "https://sanskritpath.vercel.app/#access_token=aaa&refresh_token=bbb&type=signup",
    );
    expect(params.accessToken).toBe("aaa");
    expect(params.refreshToken).toBe("bbb");
    expect(params.type).toBe("signup");
    expect(params.code).toBeNull();
    expect(params.tokenHash).toBeNull();
    expect(urlHasAuthParams("https://sanskritpath.vercel.app/#access_token=aaa")).toBe(true);
  });

  it("reads a PKCE code from the query string", () => {
    const href = "https://sanskritpath.vercel.app/auth/callback?code=pkce-code";
    expect(parseAuthParams(href).code).toBe("pkce-code");
    expect(urlHasAuthParams(href)).toBe(true);
  });

  it("reads token_hash and type for verifyOtp", () => {
    const href = "https://sanskritpath.vercel.app/auth/callback?token_hash=hashed&type=signup";
    const params = parseAuthParams(href);
    expect(params.tokenHash).toBe("hashed");
    expect(params.type).toBe("signup");
    expect(urlHasAuthParams(href)).toBe(true);
  });

  it("prefers the query string when the same key is also in the hash", () => {
    const params = parseAuthParams("https://sanskritpath.vercel.app/?code=from-query#code=from-hash");
    expect(params.code).toBe("from-query");
  });

  it("decodes an auth error from either the query or the hash", () => {
    const params = parseAuthParams(
      "https://sanskritpath.vercel.app/#error=access_denied&error_description=Email+link+is+invalid",
    );
    expect(params.error).toBe("access_denied");
    expect(params.errorDescription).toBe("Email link is invalid");
    expect(urlHasAuthParams("https://sanskritpath.vercel.app/?error=server_error")).toBe(true);
  });

  it("ignores an ordinary page URL", () => {
    const href = "https://sanskritpath.vercel.app/learn";
    const params = parseAuthParams(href);
    expect(params).toEqual({
      code: null,
      tokenHash: null,
      type: null,
      accessToken: null,
      refreshToken: null,
      error: null,
      errorCode: null,
      errorDescription: null,
    });
    expect(urlHasAuthParams(href)).toBe(false);
  });

  it("returns empty params when the href cannot be parsed", () => {
    expect(parseAuthParams("http://%")).toEqual({
      code: null,
      tokenHash: null,
      type: null,
      accessToken: null,
      refreshToken: null,
      error: null,
      errorCode: null,
      errorDescription: null,
    });
  });

  it("builds the email and OAuth redirect from the site origin", () => {
    expect(AUTH_CALLBACK_PATH).toBe("/auth/callback");
    expect(authRedirectTo("https://sanskritpath.vercel.app")).toBe(
      "https://sanskritpath.vercel.app/auth/callback",
    );
    expect(authRedirectTo("http://localhost:5173")).toBe("http://localhost:5173/auth/callback");
  });
  it("keeps error and error_code separate", () => {
    const params = parseAuthParams(
      "https://sanskritpath.vercel.app/auth/callback#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired",
    );
    expect(params.error).toBe("access_denied");
    expect(params.errorCode).toBe("otp_expired");
    expect(params.errorDescription).toBe("Email link is invalid or has expired");
    expect(urlHasAuthParams("https://sanskritpath.vercel.app/#error_code=otp_expired")).toBe(true);
  });

  it("explains an expired confirmation link", () => {
    const params = parseAuthParams(
      "https://sanskritpath.vercel.app/#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired",
    );
    const result = describeAuthFailure(params, params.errorDescription);
    expect(result.expired).toBe(true);
    expect(result.emailLikelyConfirmed).toBe(false);
    expect(result.error).toMatch(/expired/i);
    expect(result.error).toMatch(/new confirmation email/i);
  });

  it("asks the learner to sign in when the PKCE verifier is missing", () => {
    const result = describeAuthFailure(parseAuthParams("https://sanskritpath.vercel.app/auth/callback?code=abc"), "AuthPKCECodeVerifierMissingError: No verifier found");
    expect(result.emailLikelyConfirmed).toBe(true);
    expect(result.expired).toBe(false);
    expect(result.error).toMatch(/email is confirmed/i);
  });
});

describe("rewriteAuthCallbackPath", () => {
  it("treats hash errors on the home page as auth params", () => {
    expect(hrefHasAuthParams("https://sanskritpath.vercel.app/#error=access_denied&error_code=otp_expired")).toBe(true);
  });

  it("rewrites a home-page hash token to /auth/callback", () => {
    const href = "https://sanskritpath.vercel.app/#access_token=aaa&refresh_token=bbb&type=signup";
    const written = rewriteAuthCallbackPath(href);
    expect(written).toBe("/auth/callback#access_token=aaa&refresh_token=bbb&type=signup");
    expect(window.location.pathname).toBe("/auth/callback");
  });

  it("does not rewrite /reset-password", () => {
    expect(rewriteAuthCallbackPath("https://sanskritpath.vercel.app/reset-password#access_token=aaa")).toBeNull();
  });

});
