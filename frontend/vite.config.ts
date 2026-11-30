import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.ts",
    // The production sanity suite is Python under ../tests/sanity, not Vitest.
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
    exclude: ["../tests/**", "**/node_modules/**", "**/dist/**"],
  },
});
