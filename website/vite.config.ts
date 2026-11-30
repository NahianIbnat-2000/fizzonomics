import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Served from https://<user>.github.io/fizzonomics/ on GitHub Pages.
export default defineConfig({
  base: "/fizzonomics/",
  plugins: [react()],
});
