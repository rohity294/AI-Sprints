import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In production FastAPI serves the built files from the same origin,
// so API calls use relative paths and need no CORS or base URL.
// For local dev, proxy API routes to the backend on port 8000.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth': 'http://localhost:8000',
      '/complaint': 'http://localhost:8000',
      '/complaints': 'http://localhost:8000',
      '/customer': 'http://localhost:8000',
      '/review': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
    },
  },
});
