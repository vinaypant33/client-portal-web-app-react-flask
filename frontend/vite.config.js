// NOT BUILT LOCALLY - see frontend/README.md
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // the Flask API; cookies stay first-party because the browser only sees :5173
    proxy: { "/api": "http://127.0.0.1:5000" },
    // allow importing ../shared/ticket_rules.json
    fs: { allow: [".."] },
  },
  build: { outDir: "dist", sourcemap: true },
});
