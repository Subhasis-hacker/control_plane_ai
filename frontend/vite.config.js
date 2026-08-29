import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Forward any request starting with /v1 to the backend
      '/v1': {
        target: 'http://localhost:8000', // <-- Replace with your actual backend URL/port
        changeOrigin: true,
      }
    }
  }
});