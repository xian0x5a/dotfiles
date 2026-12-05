import type { PluginClientContext } from "@getpaseo/plugin/client";

// Palette: sainnhe/gruvbox-material, "medium" dark background, "material" foreground;
// the same palette as Ghostty's built-in "Gruvbox Material Dark".
const palette = {
  bg0: "#282828",
  bg1: "#32302f",
  bg3: "#45403d",
  fg0: "#d4be98",
  grey0: "#7c6f64",
  grey2: "#a89984",
  yellow: "#d8a657",
};

// Paseo's dark theme paints the main workspace with `raised` and the sidebar with
// `background`; both get bg0 so the whole window matches the terminal background.
// `control` also becomes the terminal's black and `ring` its bright black, which is
// why `ring` is grey0, Ghostty's bright black.
const gruvboxMaterialDark = {
  background: palette.bg0,
  raised: palette.bg0,
  control: palette.bg1,
  border: palette.bg3,
  foreground: palette.fg0,
  mutedForeground: palette.grey2,
  ring: palette.grey0,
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
