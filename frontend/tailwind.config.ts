const defaultTheme = require("tailwindcss/defaultTheme");

const sharedColors = {
  neutralGray: {
    white: "#FFFFFF",
    "25": "#FCFCFC",
    "50": "#FAFAFA",
    "100": "#F5F5F5",
    "200": "#E5E5E5",
    "300": "#D6D6D6",
    "400": "#A3A3A3",
    "500": "#737373",
    "600": "#525252",
    "700": "#424242",
    "800": "#292929",
    "900": "#141414",
    "950": "#0F0F0F",
  },
  brand: {
    "50": "#F2FCFC",
    "100": "#E6FCFB",
    "200": "#CAFCF9",
    "300": "#94ECE6",
    "400": "#38CBCC",
    "500": "#2DA5A6",
    "600": "#238080",
    primary: "#238080",
    "700": "#1C6566",
    "800": "#154C4D",
    "900": "#07191A",
  },
  red: {
    DEFAULT: "#B91C1C",
    "100": "#FEF2F2",
  },
  green: {
    DEFAULT: "#61790B",
    "100": "#F3FFC9",
    del: "#458253",
    "100-del": "#F1F6F2",
  },
  blue: {
    DEFAULT: "#2361DD",
    "100": "#F2F5FC",
  },
  purple: {
    DEFAULT: "#730582",
    "100": "#F7E1FA",
    "200": "#F2BDFF",
  },
  yellow: {
    DEFAULT: "#FFD601",
  },
} as const;

/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["class"],
  content: [
    "./pages/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./app/**/*.{ts,tsx}",
    "./src/**/*.{ts,tsx}",
  ],
  prefix: "",
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      fontFamily: {
        sans: ["Poppins", ...defaultTheme.fontFamily.sans],
      },
      boxShadow: {
        "button-shadow": "0px 0px 12px 4px rgba(54, 196, 197, 0.40)",
      },
      fontSize: {
        h1: "2rem",
        h2: "1.75rem",
        h3: "1.25rem",
        h4: "1.25rem",
        h5: "1.125rem",
        h6: "1.125rem",
        body1: "1rem",
        subtitle1: "1rem",
        emphasis1: "1rem",
        body2: "0.875rem",
        subtitle2: "0.875rem",
      },
      fontWeight: {
        h1: "600",
        h2: "500",
        h3: "600",
        h4: "400",
        h5: "500",
        h6: "400",
        body1: "400",
        subtitle1: "500",
        emphasis1: "600",
        body2: "400",
        subtitle2: "500",
      },
      lineHeight: {
        h1: "2.5rem",
        h2: "2rem",
        h3: "2rem",
        h4: "2rem",
        h5: "1.5rem",
        h6: "1.5rem",
        body1: "1.5rem",
        subtitle1: "1.5rem",
        emphasis1: "1.5rem",
        body2: "1.25rem",
        subtitle2: "1.25rem",
      },
      colors: {
        ...sharedColors,
        content: {
          primary: sharedColors.neutralGray["900"],
          secondary: sharedColors.neutralGray["500"],
          reverse: sharedColors.neutralGray.white,
          brand: {
            DEFAULT: sharedColors.brand["600"],
            dark: sharedColors.brand["800"],
            pop: sharedColors.brand["300"],
          },
          disabled: sharedColors.neutralGray["400"],
          favorite: sharedColors.red.DEFAULT,
          error: sharedColors.red.DEFAULT,
          success: sharedColors.green.DEFAULT,
          applied: sharedColors.green.DEFAULT,
          saved: sharedColors.purple.DEFAULT,
        },
        surface: {
          white: sharedColors.neutralGray.white,
          50: sharedColors.neutralGray["50"],
          100: sharedColors.neutralGray["100"],
          200: sharedColors.neutralGray["200"],
          brand: {
            50: sharedColors.brand["50"],
            100: sharedColors.brand["100"],
            pop: sharedColors.brand["300"],
            DEFAULT: sharedColors.brand["600"],
          },
          button: {
            reverse: sharedColors.brand["600"],
            pop: sharedColors.brand["300"],
          },
          secondary: sharedColors.neutralGray["500"],
          disabled: sharedColors.neutralGray["100"],
          reposted: sharedColors.purple["200"],
          new: sharedColors.yellow.DEFAULT,
          applied: {
            100: sharedColors.green["100"],
          },
          saved: {
            100: sharedColors.purple["100"],
          },
        },
        border: {
          input: {
            DEFAULT: sharedColors.neutralGray["500"],
            selected: sharedColors.brand["600"],
          },
          divider: sharedColors.neutralGray["200"],
          button: {
            outlined: sharedColors.brand["600"],
            contained: sharedColors.neutralGray["900"],
          },
          disabled: sharedColors.neutralGray["400"],
          reverse: sharedColors.neutralGray.white,
          brand: {
            pop: sharedColors.brand["400"],
          },
          error: sharedColors.red.DEFAULT,
        },
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
        poof: {
          "0%": { opacity: 1, transform: "scale(1)" },
          "50%": { opacity: 0.5, transform: "scale(1.05)" },
          "100%": { opacity: 0, transform: "scale(0.9)" },
        },
        keyframes: {
          wave1: {
            "0%, 100%": {
              d: "M 0 50 Q 25 40 50 50 Q 75 60 100 50 L 100 100 L 0 100 Z",
            },
            "50%": {
              d: "M 0 50 Q 25 60 50 50 Q 75 40 100 50 L 100 100 L 0 100 Z",
            },
          },
          wave2: {
            "0%, 100%": {
              d: "M 0 55 Q 25 45 50 55 Q 75 65 100 55 L 100 100 L 0 100 Z",
            },
            "50%": {
              d: "M 0 55 Q 25 65 50 55 Q 75 45 100 55 L 100 100 L 0 100 Z",
            },
          },
          float: {
            "0%, 100%": { transform: "translateY(0)" },
            "50%": { transform: "translateY(-10px)" },
          },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
        poof: "poof 0.5s ease-out forwards",
        wave1: "wave1 4s linear infinite",
        wave2: "wave2 3s linear infinite",
        float: "float 3s ease-in-out infinite",
      },
      backgroundImage: {
        "mobile-landing-background": "url(/mobile-background.svg)",
        "desktop-landing-background": "url(/desktop-background.svg)",
        "desktop-landing-background-top":
          "url('/landing/backgrounds/desktop/top.svg')",
        "mobile-landing-background-top":
          "url('/landing/backgrounds/mobile/top.svg')",
        "desktop-landing-background-bottom":
          "url('/landing/backgrounds/desktop/bottom.svg')",
        "mobile-landing-background-bottom":
          "url('/landing/backgrounds/mobile/bottom.svg')",
        "mobile-landing-background-favorite":
          "url('/landing/backgrounds/mobile/favorite.svg')",
        "desktop-landing-background-favorite":
          "url('/landing/backgrounds/desktop/favorite.svg')",
        "mobile-landing-background-jobs":
          "url('/landing/backgrounds/mobile/jobs.svg')",
        "desktop-landing-background-jobs":
          "url('/landing/backgrounds/desktop/jobs.svg')",
      },
    },
  },
  safelist: [
    "bg-mobile-landing-background-top",
    "bg-mobile-landing-background-bottom",
    "md:bg-desktop-landing-background-top",
    "md:bg-desktop-landing-background-bottom",
    "bg-mobile-landing-background-favorite",
    "md:bg-desktop-landing-background-favorite",
    "bg-mobile-landing-background-jobs",
    "md:bg-desktop-landing-background-jobs",
  ],
  plugins: [require("tailwindcss-animate")],
};
