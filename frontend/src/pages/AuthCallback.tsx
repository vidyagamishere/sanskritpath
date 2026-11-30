import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { consumeAuthRedirect } from "@/lib/auth-callback";
import { useAuth } from "@/stores/auth";

export function AuthCallbackPage() {
  const navigate = useNavigate();
  const [error, setError] = useState("");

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
      setError(result.error || "This confirmation link could not sign you in. Try logging in, or request a new email.");
    })();
    return () => {
      cancelled = true;
    };
  }, [navigate]);

  if (error) {
    return (
      <main className="mx-auto max-w-md px-6 py-16">
        <h1 className="text-3xl text-pine">We could not finish signing you in</h1>
        <p role="alert" className="mt-4">{error}</p>
        <p className="mt-6"><Link className="text-saffron underline" to="/login">Log in</Link></p>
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
