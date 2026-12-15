/** @type {import('tailwindcss').Config} */
module.exports = {
  // Same options the browser-side config used, so the generated classes match.
  darkMode: 'class',
  content: [
    '../templates/**/*.html',
    '../static/js/**/*.js',
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#eff6ff',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
        },
      },
    },
  },
  plugins: [],
};
