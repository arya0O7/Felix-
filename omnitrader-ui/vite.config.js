import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // 5173 belongs to the Hermes X frontend; this UI takes 5174 so both can run
  // side by side. axios talks to the OmniTrader service on :8100 (see src/App.jsx).
  server: {
    port: 5174,
  },
})
