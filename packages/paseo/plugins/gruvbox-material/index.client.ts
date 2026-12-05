import type { PluginClientContext } from "@getpaseo/plugin/client";

// Palette: sainnhe/gruvbox-material, "hard" dark background, "material" foreground.
const palette = {
  bg0: "#1d2021",
  bg1: "#282828",
  bg3: "#3c3836",
  fg0: "#d4be98",
  grey1: "#928374",
  grey2: "#a89984",
  yellow: "#d8a657",
};

// Paseo's dark theme paints the main workspace with `raised` and the sidebar with
// `background`, so `raised` gets bg1 to match the terminal's background and
// the frame drops to the darker bg0.
// `control` also becomes the terminal's black and `ring` its bright black.
const gruvboxMaterialDark = {
  background: palette.bg0,
  raised: palette.bg1,
  control: palette.bg3,
  border: palette.bg3,
  foreground: palette.fg0,
  mutedForeground: palette.grey2,
  ring: palette.grey1,
  accent: palette.yellow,
};

export default function contribute(client: PluginClientContext) {
  return client.addTheme({
    id: "gruvbox-material-dark",
    name: "Gruvbox Material Dark",
    appearance: "dark",
    colors: gruvboxMaterialDark,
  });
}
