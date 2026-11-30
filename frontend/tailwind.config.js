/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#101827',
        paper: '#f6f8fb',
        brand: '#6658e8',
        mint: '#b8f2dc',
      },
      boxShadow: {
        soft: '0 18px 50px rgba(16, 24, 39, 0.08)',
      },
    },
  },
  plugins: [],
}
