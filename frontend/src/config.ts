// Where the backend lives. Read at build time from VITE_API_URL (a plain, non-secret address).
// - Set: use it (for example the Render address of the test backend).
// - Not set while developing locally: use "" so calls go to the local proxy (see vite.config.ts).
// - Not set in a built site: null, meaning "backend not connected".
export function resolveApiBase(env: { VITE_API_URL?: string; DEV: boolean }): string | null {
  const url = env.VITE_API_URL?.trim();
  if (url) return url.replace(/\/+$/, "");
  return env.DEV ? "" : null;
}

export const apiBase = resolveApiBase(import.meta.env);
