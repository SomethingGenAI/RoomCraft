import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// /api/* is forwarded to the FastAPI dev server, so the browser never needs CORS locally.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': { target: 'http://localhost:8000', rewrite: (path) => path.replace(/^\/api/, '') },
    },
  },
})
