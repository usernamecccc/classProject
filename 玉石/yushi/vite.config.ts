import { defineConfig } from 'vite'

export default defineConfig({
  root: '.',
  publicDir: 'public',
  build: {
    rollupOptions: {
      input: {
        main: 'index.html',
        origins: 'origins.html',
        mines: 'mines.html',
        craft: 'craft.html',
        today: 'today.html',
      },
    },
  },
})
