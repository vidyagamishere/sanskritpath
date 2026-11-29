/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#1A1A1A",
        pine: "#0F3D33",
        leaf: "#2B8A6E",
        saffron: "#E07A3D",
        cream: "#F7F1E3",
        rose: "#C64B4B",
        gold: "#D4A017",
      },
      fontFamily: {
        sans: ["Source Sans 3", "ui-sans-serif", "system-ui", "sans-serif"],
        deva: ["Noto Sans Devanagari", "Source Sans 3", "sans-serif"],
      },
    },
  },
  plugins: [],
};
