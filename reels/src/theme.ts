// The whole visual identity lives here. Change it once, every episode follows.
export const theme = {
  paper: "#FBFAF5",
  ink: "#1D1C1A",
  muted: "#8B867C",
  faint: "#E4E0D6",
  accent: "#D8432E", // red pencil
  serif: "Newsreader, Georgia, serif",
  hand: "Caveat, cursive",
  sans: "Inter, system-ui, sans-serif",
  series: "Jejak",
  author: "Given Sean",
} as const;

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;

// Instagram covers the top and bottom of a Reel with its own interface.
export const SAFE = { top: 210, bottom: 400, side: 84 } as const;
