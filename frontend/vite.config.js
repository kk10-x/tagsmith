import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Proxy API + health to the FastAPI backend during dev so the frontend can use
// same-origin relative paths (which also work when the SPA is served from the
// backend container in production).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    },
  },
})
