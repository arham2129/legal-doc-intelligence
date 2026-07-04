/**
 * Centralized design tokens for the Legal Document Intelligence dashboard.
 *
 * Synthesized from: shadcn/ui dashboard blocks, Sneat admin template,
 * Creative Tim Material Dashboard. Targets a premium ~$500 admin template
 * visual quality bar.
 */

export const tokens = {
  colors: {
    primary: {
      50: "hsl(226, 100%, 97%)",
      100: "hsl(226, 100%, 94%)",
      200: "hsl(226, 100%, 87%)",
      300: "hsl(226, 97%, 78%)",
      400: "hsl(226, 93%, 68%)",
      500: "hsl(226, 83%, 59%)",
      600: "hsl(226, 76%, 52%)",
      700: "hsl(226, 72%, 46%)",
      800: "hsl(226, 64%, 38%)",
      900: "hsl(226, 56%, 31%)",
    },
    neutral: {
      50: "hsl(210, 40%, 98%)",
      100: "hsl(210, 33%, 96%)",
      200: "hsl(214, 32%, 91%)",
      300: "hsl(213, 27%, 84%)",
      400: "hsl(215, 20%, 65%)",
      500: "hsl(215, 16%, 47%)",
      600: "hsl(215, 19%, 35%)",
      700: "hsl(215, 25%, 27%)",
      800: "hsl(217, 33%, 17%)",
      900: "hsl(222, 47%, 11%)",
      950: "hsl(229, 84%, 5%)",
    },
    success: "hsl(142, 76%, 36%)",
    successLight: "hsl(142, 76%, 94%)",
    warning: "hsl(38, 92%, 50%)",
    warningLight: "hsl(38, 92%, 94%)",
    danger: "hsl(0, 84%, 60%)",
    dangerLight: "hsl(0, 84%, 95%)",
    info: "hsl(199, 89%, 48%)",
    infoLight: "hsl(199, 89%, 94%)",
    surface: {
      DEFAULT: "hsl(0, 0%, 100%)",
      raised: "hsl(210, 40%, 98%)",
      overlay: "hsla(0, 0%, 0%, 0.5)",
    },
    border: {
      DEFAULT: "hsl(214, 32%, 91%)",
      subtle: "hsl(210, 33%, 96%)",
    },
    text: {
      primary: "hsl(222, 47%, 11%)",
      secondary: "hsl(215, 16%, 47%)",
      muted: "hsl(215, 20%, 65%)",
    },
  },
  spacing: {
    page: "24px",
    section: "24px",
    card: "24px",
    element: "16px",
    xs: "4px",
    sm: "8px",
    md: "12px",
    lg: "16px",
    xl: "24px",
    "2xl": "32px",
    "3xl": "48px",
  },
  radius: {
    sm: "6px",
    md: "8px",
    lg: "12px",
    xl: "16px",
    full: "9999px",
  },
  shadow: {
    sm: "0 1px 2px 0 rgba(0, 0, 0, 0.05)",
    md: "0 4px 6px -1px rgba(0, 0, 0, 0.07), 0 2px 4px -2px rgba(0, 0, 0, 0.05)",
    lg: "0 10px 15px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -4px rgba(0, 0, 0, 0.05)",
    xl: "0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.05)",
  },
  typography: {
    h1: { size: "30px", weight: "700", lineHeight: "36px" },
    h2: { size: "24px", weight: "600", lineHeight: "32px" },
    h3: { size: "20px", weight: "600", lineHeight: "28px" },
    h4: { size: "16px", weight: "600", lineHeight: "24px" },
    body: { size: "14px", weight: "400", lineHeight: "20px" },
    bodyLg: { size: "16px", weight: "400", lineHeight: "24px" },
    caption: { size: "12px", weight: "400", lineHeight: "16px" },
    label: { size: "13px", weight: "500", lineHeight: "18px" },
    metric: { size: "28px", weight: "700", lineHeight: "34px" },
    metricSm: { size: "20px", weight: "600", lineHeight: "28px" },
  },
  sidebar: {
    width: "260px",
    collapsedWidth: "72px",
  },
} as const;

/** Chart color palette — derived from tokens. */
export const chartColors = [
  "hsl(226, 83%, 59%)",   // primary-500
  "hsl(142, 76%, 36%)",   // success
  "hsl(38, 92%, 50%)",    // warning
  "hsl(280, 65%, 60%)",   // purple
  "hsl(199, 89%, 48%)",   // info
  "hsl(340, 75%, 55%)",   // rose
] as const;
