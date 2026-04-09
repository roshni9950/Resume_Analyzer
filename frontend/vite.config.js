import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";


// Keep the frontend development server simple and proxy API calls to FastAPI.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/analyze": "http://127.0.0.1:8000"
    }
  }
});
