import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // "@/" is src/, the import alias shadcn and Componentry components expect.
  resolve: { alias: { "@": "/src" } },
  // 5173 is the origin the backend's CORS setting allows.
  server: { port: 5173, strictPort: true },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
});
