import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Relative base so the same build works at any mount path — served from root in
// local dev and behind a /tagsmith/ prefix when a reverse proxy strips it.
// Runtime URLs are resolved against document.baseURI (see lib/api.js), so no
// build-time host is baked in. The dev server proxies the API to FastAPI.
export default defineConfig({
  base: './',
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    },
  },
})
