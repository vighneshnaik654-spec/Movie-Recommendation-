/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          main: '#141414',
          secondary: '#1C1C1C',
          card: '#222222',
          elevated: '#292929',
          border: '#353535',
          textPrimary: '#F5F5F5',
          textSecondary: '#A3A3A3',
          accent: '#D4A373',
          accentHover: '#E5A93C'
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        cinematic: ['Cinzel', 'Georgia', 'serif'],
      }
    },
  },
  plugins: [],
}
