/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#07111d',
          900: '#0c1b2d',
          800: '#10243a',
          700: '#1e3a5f',
        },
      },
    },
  },
  plugins: [],
};
