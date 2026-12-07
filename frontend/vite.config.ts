/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // Load every variable (not just VITE_*) so dev-only settings stay out of the client bundle.
  const env = loadEnv(mode, process.cwd(), '')
  const apiProxyTarget = env.API_PROXY_TARGET || 'http://localhost:8000'

  return {
    // GitHub Pages serves the site from /<repo>/; set BASE_PATH for that build only.
    base: env.BASE_PATH || '/',
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      // Tests compare pinned values with the backend and the ML records; the dev server keeps the default.
      ...(mode === 'test' ? { fs: { allow: ['..'] } } : {}),
      proxy: {
        // Anchored: a bare '/health' prefix would also capture '/healthcare-ai-thesis/' (the Pages base).
        '^/api(/|$)': { target: apiProxyTarget, changeOrigin: true },
        '^/health$': { target: apiProxyTarget, changeOrigin: true },
      },
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      restoreMocks: true,
      unstubGlobals: true,
      unstubEnvs: true,
    },
  }
})
