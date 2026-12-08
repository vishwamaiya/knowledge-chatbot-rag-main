// The embeddable chat widget: one self-contained script, dist/widget.js, added beside the admin app's build.
import { defineConfig } from 'vite';

export default defineConfig({
  publicDir: false,
  // company pages and servers may not declare UTF-8: escape every non-ASCII character in the script
  esbuild: { charset: 'ascii' },
  build: {
    outDir: 'dist',
    emptyOutDir: false,
    lib: { entry: 'src/widget/entry.ts', formats: ['iife'], name: 'KnowledgeChatWidget', fileName: () => 'widget.js' }
  }
});
