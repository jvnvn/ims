/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Public address of the backend, set at build time. Never put a secret here. */
  readonly VITE_API_URL?: string;
}
