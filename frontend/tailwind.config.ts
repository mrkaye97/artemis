const defaultTheme = require("tailwindcss/defaultTheme");

const sharedColors = {
  neutralGray: {
    white: "#FFFFFF",
    "25": "#F5F3ED",
    "50": "#E8E6DD",
    "100": "#D4D2C8",
    "200": "#B8B6AC",
    "300": "#9C9A90",
    "400": "#7A7870",
    "500": "#5C5A52",
    "600": "#3F3E38",
    "700": "#2C2B27",
    "800": "#1F1E1B",
    "900": "#14140F",
    "950": "#0A0A08",
  },
  brand: {
    "50": "#E8F2F0",
    "100": "#D1E5E1",
    "200": "#A3CBC3",
    "300": "#75B1A5",
    "400": "#5A9B8D",
    "500": "#4A8577",
    "600": "#3D6F61",
    primary: "#3D6F61",
    "700": "#2F5449",
    "800": "#1F3A32",
    "900": "#14261F",
  },
  accent: {
    sage: "#B4C7A4",
    lime: "#C8DC91",
    cream: "#F5F3ED",
    mint: "#A8D5BA",
  },
  red: {
    DEFAULT: "#E07A5F",
    "100": "#FCEEE9",
  },
  green: {
    DEFAULT: "#81B29A",
    "100": "#E8F2ED",
    del: "#81B29A",
    "100-del": "#E8F2ED",
  },
  blue: {
    DEFAULT: "#6A9FB5",
    "100": "#E8F1F5",
  },
  purple: {
    DEFAULT: "#9D84B7",
    "100": "#F0EDF5",
    "200": "#E4DDF0",
  },
  yellow: {
    DEFAULT: "#E9C46A",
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
        sans: ["Inter", ...defaultTheme.fontFamily.sans],
      },
      boxShadow: {
        "button-shadow": "0px 2px 8px rgba(61, 101, 144, 0.15)",
        "card": "0px 2px 8px rgba(0, 0, 0, 0.3), 0px 1px 2px rgba(0, 0, 0, 0.2)",
        "card-hover": "0px 8px 24px rgba(0, 0, 0, 0.4), 0px 2px 6px rgba(0, 0, 0, 0.3)",
        "glow": "0px 0px 24px rgba(25, 145, 255, 0.15)",
        "glow-lg": "0px 0px 48px rgba(25, 145, 255, 0.2)",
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
        h1: "700",
        h2: "600",
        h3: "600",
        h4: "500",
        h5: "500",
        h6: "500",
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
          primary: "#FFFFFF",
          secondary: sharedColors.neutralGray["100"],
          reverse: sharedColors.brand["900"],
          brand: {
            DEFAULT: sharedColors.brand["400"],
            dark: sharedColors.brand["600"],
            pop: sharedColors.brand["300"],
          },
          disabled: sharedColors.neutralGray["600"],
          favorite: sharedColors.red.DEFAULT,
          error: sharedColors.red.DEFAULT,
          success: sharedColors.green.DEFAULT,
          applied: sharedColors.green.DEFAULT,
          saved: sharedColors.purple.DEFAULT,
        },
        surface: {
          white: sharedColors.neutralGray.white,
          50: "#234238",
          100: sharedColors.brand["700"],
          200: sharedColors.brand["600"],
          brand: {
            50: sharedColors.brand["900"],
            100: sharedColors.brand["800"],
            pop: sharedColors.brand["400"],
            DEFAULT: sharedColors.brand["600"],
          },
          button: {
            reverse: sharedColors.brand["600"],
            pop: sharedColors.brand["500"],
          },
          secondary: sharedColors.neutralGray["700"],
          disabled: sharedColors.neutralGray["800"],
          reposted: sharedColors.purple["900"] + "40",
          new: sharedColors.yellow.DEFAULT + "40",
          applied: {
            100: sharedColors.green.DEFAULT + "20",
          },
          saved: {
            100: sharedColors.purple.DEFAULT + "20",
          },
        },
        border: {
          input: {
            DEFAULT: sharedColors.neutralGray["600"],
            selected: sharedColors.brand["500"],
          },
          divider: sharedColors.neutralGray["700"],
          button: {
            outlined: sharedColors.brand["500"],
            contained: sharedColors.neutralGray["700"],
          },
          disabled: sharedColors.neutralGray["700"],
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
