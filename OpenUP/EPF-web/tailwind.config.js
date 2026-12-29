/**
 * Tailwind CSS configuration file.
 * Sets the design system colors and typography based on the blueprint.
 */
/** @type {import('tailwindcss').Config}
 */
module.exports = {
  content: [
    "./src/**/*.{astro,html,js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Base colors: Deep Navy / Dark Charcoal
        'base-900': '#0A0A1E', // Deep Navy
        'base-950': '#020205', // Dark Charcoal (almost black)
        'accent-cyan': '#00f0ff', // Electric Cyan
        'accent-indigo': '#7f00ff', // Vibrant Indigo
        'neutral-200': '#E0E0FF', // Light text/surface
      },
      fontFamily: {
        // Typography: Inter or Plus Jakarta Sans
        // Assuming Inter is standard if not specified otherwise.
        sans: ['Inter', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 1s ease-out forwards',
      },
      keyframes: {
        'fadeIn': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
      }
    },
  },
  plugins: [],
}