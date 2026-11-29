import { supabase } from "@/lib/supabase";
import { useAuth } from "@/stores/auth";

const base = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export async function api<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) headers.set("Content-Type", "application/json");
  const token = useAuth.getState().token;
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${base}${path}`, { ...init, headers });
  if (response.status === 401 && retry && supabase) {
    const refreshed = await supabase.auth.refreshSession();
    const next = refreshed.data.session?.access_token;
    if (next) {
      useAuth.getState().setToken(next);
      return api<T>(path, init, false);
    }
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const appName = import.meta.env.VITE_APP_NAME || "SanskritPath";
export const defaultCourse = import.meta.env.VITE_DEFAULT_COURSE || "sa-en";
