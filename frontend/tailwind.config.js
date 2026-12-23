/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'sans-serif'],
        serif: ['Playfair Display', 'Georgia', 'Cambria', 'Times New Roman', 'serif'],
      },
      colors: {
        brand: {
          50: '#fbf0eb',
          100: '#f5ddd3',
          200: '#ebbda9',
          500: '#d46d4b',
          600: '#c95d3b',
          700: '#b04b2c',
          900: '#722c17',
        },
        forest: {
          700: '#24473b',
          800: '#1d3c31',
          900: '#18332a',
          950: '#11251e',
        },
        cream: {
          50: '#fcfbf7',
          100: '#f7f3ea',
          200: '#f1ebe0',
          300: '#e8e0d2',
        },
        ink: {
          900: '#1e2421',
          700: '#3c4540',
          500: '#646e68',
        },
      },
    },
  },
  plugins: [],
};
