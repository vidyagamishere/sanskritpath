/** Must be imported before the Supabase client is created so hash tokens are not lost. */
export const initialHref = typeof window !== "undefined" ? window.location.href : "";
