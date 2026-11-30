import { initialHref as _preserveInitialUrl } from "@/lib/initial-url";
import { createClient, type SupabaseClient } from "@supabase/supabase-js";

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_ANON_KEY;

export const supabase: SupabaseClient | null = url && key
  ? createClient(url, key, {
      auth: {
        detectSessionInUrl: true,
        persistSession: true,
        autoRefreshToken: true,
      },
    })
  : null;

export const devPreviewEnabled =
  import.meta.env.VITE_DEV_PREVIEW === "true" || (import.meta.env.DEV && !url);

void _preserveInitialUrl;
