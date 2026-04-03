import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// https://vitejs.dev/config/
export default defineConfig({
    plugins: [react()],
    define: {
        'process.env.NODE_ENV': JSON.stringify('production')
    },
    build: {
        outDir: 'dist',
        lib: {
            entry: './main.jsx',
            name: 'Chatbot',
            formats: ['es'],
            fileName: () => 'js/chatbot.js'
        },
        rollupOptions: {
            output: {
                entryFileNames: 'js/chatbot.js',
                assetFileNames: (assetInfo) => {
                    if (assetInfo.name === 'style.css') return 'css/chatbot.css';
                    return 'assets/[name]-[hash][extname]';
                }
            }
        }
    },
    server: {
        port: 3000,
        open: true,
    }
})
