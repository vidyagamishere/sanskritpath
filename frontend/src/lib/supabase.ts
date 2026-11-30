import { initialHref as _preserveInitialUrl } from "@/lib/initial-url";
import { createClient, type SupabaseClient } from "@supabase/supabase-js";

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_ANON_KEY;

export const supabase: SupabaseClient | null = url && key
  ? createClient(url, key, {
      auth: {
        // Implicit grant puts tokens in the URL hash so a confirmation email
        // opened on another phone or browser can still sign the learner in
        // (PKCE would require the code verifier from the original tab).
        flowType: "implicit",
        detectSessionInUrl: true,
        persistSession: true,
        autoRefreshToken: true,
      },
    })
  : null;

export const devPreviewEnabled =
  import.meta.env.VITE_DEV_PREVIEW === "true" || (import.meta.env.DEV && !url);

void _preserveInitialUrl;
