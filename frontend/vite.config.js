import react from '@vitejs/plugin-react';
import {defineConfig, loadEnv} from 'vite';

export default defineConfig(({command, mode}) => {
  if (command === 'build') {
    const url = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_URL?.trim();
    if (!url || !/^https:\/\/[^/?#\s@]+\/api\/v1\/?$/.test(url)) {
      throw new Error('Set VITE_API_URL to the HTTPS backend URL ending in /api/v1.');
    }
  }
  return {plugins: [react()]};
});
