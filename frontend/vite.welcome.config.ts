import { defineConfig, mergeConfig } from 'vite'

import appConfig from './vite.config.ts'

// Builds only the public welcome page. The normal build contains only the app.
export default mergeConfig(
  appConfig,
  defineConfig({
    // GitHub Pages serves it from a subfolder.
    base: './',
    build: {
      outDir: 'dist-welcome',
      rolldownOptions: { input: 'welcome.html' },
    },
  }),
)
