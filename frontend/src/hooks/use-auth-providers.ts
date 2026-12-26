import { useEffect, useState } from "react";

// Read public provider availability; never offer a disabled OAuth flow.
export function useAuthProviders() {
  const [providers, setProviders] = useState({ github: false, google: false });
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 5000);
    fetch(`${import.meta.env.VITE_SUPABASE_URL}/auth/v1/settings`, {
      headers: { apikey: import.meta.env.VITE_SUPABASE_ANON_KEY },
      signal: controller.signal,
    }).then(async (response) => {
      if (!response.ok) return;
      const settings = await response.json();
      if (!controller.signal.aborted) {
        setProviders({ github: settings.external?.github === true, google: settings.external?.google === true });
      }
    }).catch(() => { /* Email/password remains available if settings cannot load. */ })
      .finally(() => window.clearTimeout(timer));
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, []);
  return providers;
}
