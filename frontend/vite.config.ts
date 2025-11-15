import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { TanStackRouterVite } from "@tanstack/router-plugin/vite";
import path from "path";

export default defineConfig({
  plugins: [TanStackRouterVite(), react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
      components: path.resolve(__dirname, "./src/components"),
      common: path.resolve(__dirname, "./src/common"),
      hooks: path.resolve(__dirname, "./src/hooks"),
      types: path.resolve(__dirname, "./src/types"),
      utils: path.resolve(__dirname, "./src/utils.ts"),
    },
  },
  server: {
    port: 3000,
    proxy: {
      "/api": {
        target:
          process.env.NODE_ENV === "development"
            ? "http://localhost:8000"
            : "https://api.zensearch.jobs",
        changeOrigin: true,
      },
      "/docs": {
        target:
          process.env.NODE_ENV === "development"
            ? "http://localhost:8000"
            : "https://api.zensearch.jobs",
        changeOrigin: true,
      },
      "/openapi.json": {
        target:
          process.env.NODE_ENV === "development"
            ? "http://localhost:8000"
            : "https://api.zensearch.jobs",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
