/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#081827',
          900: '#0F2942',
          800: '#163A5C',
          700: '#1E4E79',
          600: '#2563A8',
          100: '#E6EFF8',
          50: '#F2F6FB',
        },
        tealbrand: {
          600: '#0D9488',
          700: '#0F766E',
          50: '#F0FDFA',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
