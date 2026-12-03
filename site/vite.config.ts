import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Base path from when this site was served at https://aiwithrakshi-dev.github.io/aiwithrakshi-dev/
// (GitHub Pages now forwards that address to https://aiwithrakshith.tech; see ../redirect/).
export default defineConfig({
  plugins: [react()],
  base: '/aiwithrakshi-dev/',
})
