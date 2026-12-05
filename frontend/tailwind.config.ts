import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      animation: {
        "fade-in": "fade-in 280ms ease-out both",
        "live-pulse": "live-pulse 2s ease-in-out infinite",
        "flow": "flow 1.8s ease-in-out infinite"
      },
      keyframes: {
        "fade-in": {
          from: { opacity: "0", transform: "translateY(4px)" },
          to: { opacity: "1", transform: "translateY(0)" }
        },
        "live-pulse": {
          "0%, 100%": { opacity: ".55", transform: "scale(.92)" },
          "50%": { opacity: "1", transform: "scale(1.08)" }
        },
        flow: {
          "0%": { transform: "translateX(-100%)" },
          "100%": { transform: "translateX(300%)" }
        }
      },
      colors: {
        ink: "#172033",
        rose: "#E11D48"
      }
    }
  },
  plugins: []
};

export default config;
