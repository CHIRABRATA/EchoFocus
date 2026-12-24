/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        charcoal: {
          950: "#0B0D12",
          900: "#12151E",
          800: "#1A1F2E",
          700: "#262D40",
        },
      },
    },
  },
  plugins: [],
};

