import type { PluginClientContext } from "@getpaseo/plugin/client";

// Palette: sainnhe/gruvbox-material, "medium" dark background, "material" foreground;
// the same palette as Ghostty's built-in "Gruvbox Material Dark".
const palette = {
  bgDim: "#1b1b1b",
  bg0: "#282828",
  bg1: "#32302f",
  bg3: "#45403d",
  bg5: "#5a524c",
  fg0: "#d4be98",
  grey0: "#7c6f64",
  grey2: "#a89984",
  yellow: "#d8a657",
};

// Paseo's dark theme paints the main workspace with `raised`; it gets bg0 to match the
// terminal background. Paseo's built-in dark themes all keep the sidebar darker than
// the workspace, and without that step the window reads flat, so the sidebar gets bg_dim.
// Surfaces and sidebar states left unset are derived by mixing the background with the
// cream foreground, which turns muddy brown, so every one is set from the palette.
// `control` also becomes the terminal's black and `ring` its bright black, which is
// why `ring` is grey0, Ghostty's bright black.
const gruvboxMaterialDark = {
  background: palette.bg0,
  raised: palette.bg0,
  control: palette.bg1,
  border: palette.bg3,
  surface3: palette.bg3,
  surface4: palette.bg5,
  sidebar: palette.bgDim,
  sidebarHover: palette.bg0,
  sidebarSelected: palette.bg1,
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
