import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// While developing, every call to /api goes to the Python server (api.py),
// so the site and the server look like one address and no CORS is needed.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://localhost:8000' },
  },
})
