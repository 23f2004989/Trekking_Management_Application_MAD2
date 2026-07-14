import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  base: '/static/frontend/',
  build: {
    outDir: '../static/frontend',
    emptyOutDir: true,
    rollupOptions: {
      output:{
        entryFileNames: "main.js",
        chunkFileNames: "main.js",
        assetFileNames: "main.[ext]"
      }
    },
  }
})
