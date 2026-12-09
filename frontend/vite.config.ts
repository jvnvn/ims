/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// In development, calls to /api go to the local backend, so the browser sees one address.
// A built site is served from the subpath /ims/ (GitHub Pages project site). Override with
// VITE_BASE_PATH (for example "/" for a custom domain).
export default defineConfig(({ mode }) => ({
  base: loadEnv(mode, ".", "VITE_").VITE_BASE_PATH || (mode === "production" ? "/ims/" : "/"),
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  test: { environment: "jsdom" },
}));
