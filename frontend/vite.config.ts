import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import { TanStackRouterVite } from "@tanstack/router-plugin/vite";
import path from "path";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");

  return {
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
    preview: {
      allowedHosts: [
        "localhost",
        ...(env.VITE_HOST ?? "").split(",").map((host) => host.trim()),
      ].filter((host): host is string => Boolean(host)),
    },
  };
});
