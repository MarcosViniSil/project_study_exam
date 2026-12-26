import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The FastAPI app exposes routers at the root (e.g. /courses, /users).
// In dev we proxy /api -> backend and strip the prefix so the frontend can
// always talk to "/api/...". In production set VITE_API_URL to the API origin.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
