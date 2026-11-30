import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { consumeAuthRedirect } from "@/lib/auth-callback";
import { useAuth } from "@/stores/auth";

export function AuthCallbackPage() {
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [emailLikelyConfirmed, setEmailLikelyConfirmed] = useState(false);
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const result = await consumeAuthRedirect();
      if (cancelled) return;
      if (result.session?.access_token) {
        useAuth.getState().setToken(result.session.access_token);
        navigate("/learn", { replace: true });
        return;
      }
      useAuth.getState().setReady(true);
      setEmailLikelyConfirmed(result.emailLikelyConfirmed);
      setExpired(result.expired);
      setError(result.error || "This confirmation link could not sign you in. Try logging in, or request a new email.");
    })();
    return () => {
      cancelled = true;
    };
  }, [navigate]);

  if (error) {
    const title = emailLikelyConfirmed
      ? "Email confirmed"
      : expired
        ? "This link has expired"
        : "We could not finish signing you in";
    return (
      <main className="mx-auto max-w-md px-6 py-16">
        <h1 className="text-3xl text-pine">{title}</h1>
        <p role="alert" className="mt-4">{error}</p>
        <p className="mt-6 flex flex-wrap gap-4">
          <Link className="rounded-full bg-saffron px-5 py-3 font-semibold text-cream" to="/login">
            {emailLikelyConfirmed || expired ? "Sign in" : "Log in"}
          </Link>
          {expired && (
            <span className="self-center text-sm">On the login page, use “Resend confirmation email” if your account is not confirmed yet.</span>
          )}
        </p>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-md px-6 py-16">
      <h1 className="text-3xl text-pine">Signing you in…</h1>
      <p className="mt-4">Please wait while we confirm your email.</p>
    </main>
  );
}
