// The embeddable chat widget: one self-contained script, dist/widget.js, added beside the admin app's build.
import { defineConfig } from 'vite';

export default defineConfig({
  publicDir: false,
  build: {
    outDir: 'dist',
    emptyOutDir: false,
    lib: { entry: 'src/widget/entry.ts', formats: ['iife'], name: 'KnowledgeChatWidget', fileName: () => 'widget.js' }
  }
});
