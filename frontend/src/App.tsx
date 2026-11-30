import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect } from "react";
import { BrowserRouter, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { AUTH_CALLBACK_PATH, urlHasAuthParams } from "@/lib/auth-callback";
import { supabase } from "@/lib/supabase";
import { AuthCallbackPage } from "@/pages/AuthCallback";
import {
  AdminPage,
  AuthPage,
  ForgotPasswordPage,
  LandingPage,
  LeaderboardPage,
  LearnPage,
  LessonPage,
  NotFoundPage,
  OnboardingPage,
  ProfilePage,
  RequireAuth,
  ResetPasswordPage,
  ReviewPage,
  SettingsPage,
  ShopPage,
} from "@/pages/Screens";
import { GuestLearnPage, GuestLessonPage, GuestMigration } from "@/pages/Guest";
import { useAuth } from "@/stores/auth";

const queryClient = new QueryClient();

function CaptureAuthParams() {
  const location = useLocation();
  const navigate = useNavigate();
  useEffect(() => {
    if (location.pathname === AUTH_CALLBACK_PATH) return;
    if (location.pathname === "/reset-password") return;
    const href = window.location.href;
    if (urlHasAuthParams(href)) {
      navigate(`${AUTH_CALLBACK_PATH}${location.search}${location.hash}`, { replace: true });
    }
  }, [location.hash, location.pathname, location.search, navigate]);
  return null;
}

export default function App() {
  useEffect(() => {
    const saved = sessionStorage.getItem("sp_token");
    if (!supabase) {
      useAuth.getState().setToken(saved);
      return;
    }
    void supabase.auth.getSession().then(({ data }) => {
      useAuth.getState().setToken(data.session?.access_token || saved);
    });
    const listener = supabase.auth.onAuthStateChange((_event, session) => {
      useAuth.getState().setToken(session?.access_token || null);
    });
    return () => listener.data.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if ("serviceWorker" in navigator && import.meta.env.PROD) {
      void navigator.serviceWorker.register("/sw.js");
    }
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <GuestMigration />
      <BrowserRouter>
        <CaptureAuthParams />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/signup" element={<AuthPage mode="signup" />} />
          <Route path="/auth/callback" element={<AuthCallbackPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/try" element={<GuestLearnPage />} />
          <Route path="/try/lesson/:lessonId" element={<GuestLessonPage />} />
          <Route element={<RequireAuth />}>
            <Route path="/onboarding" element={<OnboardingPage />} />
            <Route path="/learn" element={<LearnPage />} />
            <Route path="/lesson/:lessonId" element={<LessonPage />} />
            <Route path="/review" element={<ReviewPage />} />
            <Route path="/leaderboard" element={<LeaderboardPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/shop" element={<ShopPage />} />
            <Route path="/admin" element={<AdminPage />} />
          </Route>
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
