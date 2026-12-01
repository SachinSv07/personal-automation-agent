import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// When the FastAPI backend is ready, proxy API calls here, e.g.:
// server: { proxy: { '/api': 'http://localhost:8000' } }
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  return {
    plugins: [react(), tailwindcss()],
    define: {
      'import.meta.env.API_BASE_URL': JSON.stringify(env.API_BASE_URL),
    },
  }
})
