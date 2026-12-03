import process from 'node:process'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// No Docker o backend e o MinIO respondem pelos nomes dos servicos. Fora do Docker
// (npm run dev local), sobrescreva com VITE_PROXY_API / VITE_PROXY_MINIO.
const apiTarget = process.env.VITE_PROXY_API || 'http://backend:8000'
const minioTarget = process.env.VITE_PROXY_MINIO || 'http://minio:9000'

export default defineConfig({
  plugins: [react()],

  server: {
    host: '0.0.0.0',
    // O ponto inicial libera tactify.com.br e qualquer subdominio (ex.: www).
    allowedHosts: ['.tactify.com.br'],
    // Usado quando o front e acessado direto pela porta 12000, sem o nginx.
    proxy: {
      '/api': {
        target: apiTarget,
        // Mantem o Host original para os cookies e o CSRF do Django.
        changeOrigin: false,
      },
      '/minio': {
        target: minioTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/minio/, ''),
      },
    },
  },
})
