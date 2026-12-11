import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The Flask API to send /api requests to. Local by default; set API_TARGET
// to use another server, e.g. our PythonAnywhere deployment.
const API_TARGET = process.env.API_TARGET || 'http://localhost:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Flask serves these at the root, so strip the /api prefix the
      // frontend uses to keep its own routes out of the way.
      '/api': {
        target: API_TARGET,
        // A remote host routes by its own name, so send that, not localhost.
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
