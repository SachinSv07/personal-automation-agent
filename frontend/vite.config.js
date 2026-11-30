import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// When the FastAPI backend is ready, proxy API calls here, e.g.:
// server: { proxy: { '/api': 'http://localhost:8000' } }
export default defineConfig({
  plugins: [react(), tailwindcss()],
})
