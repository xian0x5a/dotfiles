import type { PluginClientContext } from "@getpaseo/plugin/client";

// Palette: sainnhe/gruvbox-material, "material" foreground. Ghostty's built-in
// "Gruvbox Material Dark" uses the "medium" background.
// Two background contrasts are registered while comparing them; drop the loser.
const foregroundColors = {
  foreground: "#d4be98", // fg0
  mutedForeground: "#a89984", // grey2
  // Green, not the Gruvbox yellow: Paseo's fixed, unthemeable warning colors
  // (#c09664, #b37824) are amber, and a yellow accent reads as "needs attention".
  accent: "#a9b665", // green
};

// Paseo's dark theme paints the main workspace with `raised`, the sidebar with
// `sidebar` (default: `background`), the terminal's black with `control` and its
// bright black with `ring`.

// Medium: the workspace gets bg0 to match Ghostty's background. Paseo's built-in dark
// themes all keep the sidebar darker than the workspace, and without that step the
// window reads flat, so the sidebar gets bg_dim. Surfaces and sidebar states left
// unset are derived by mixing the background with the cream foreground, which turns
// muddy brown, so every one is set from the palette.
const mediumColors = {
  ...foregroundColors,
  background: "#282828", // bg0
  raised: "#282828", // bg0
  control: "#32302f", // bg1
  border: "#45403d", // bg3
  // surface3 fills the user message bubble and every pressed, hovered and selected
  // state. bg3 made the bubble a heavy slab the color of the borders; bg_statusline2
  // sits one step lower, still above `control`.
  surface3: "#3a3735", // bg_statusline2
  surface4: "#5a524c", // bg5
  sidebar: "#1b1b1b", // bg_dim
  sidebarHover: "#282828", // bg0
  sidebarSelected: "#32302f", // bg1
  ring: "#7c6f64", // grey0, Ghostty's bright black
};

// Hard: surfaces follow the Obsidian "Material Gruvbox" theme (AllJavi) used in the
// knowledge base, which pairs original Gruvbox backgrounds with Material text. The
// sidebar gets its background-secondary, the workspace its background-primary
// (Ghostty's background too), controls its background-primary-alt and borders its
// modifier-border. Every surface is set so Paseo derives none of them muddy brown.
const hardColors = {
  ...foregroundColors,
  background: "#1d2021", // dark0-hard
  raised: "#282828", // dark0
  control: "#32302f", // dark0-soft
  border: "#3c3836", // dark1
  surface3: "#3c3836", // dark1
  surface4: "#504945", // dark2
  sidebar: "#1d2021", // dark0-hard
  sidebarHover: "#282828", // dark0
  sidebarSelected: "#32302f", // dark0-soft
  ring: "#928374", // gray
};

export default function contribute(client: PluginClientContext) {
  const themeCleanups = [
    client.addTheme({
      id: "gruvbox-material-dark",
      name: "Gruvbox Material Dark",
      appearance: "dark",
      colors: mediumColors,
    }),
    client.addTheme({
      id: "gruvbox-material-dark-hard",
      name: "Gruvbox Material Dark Hard",
      appearance: "dark",
      colors: hardColors,
    }),
  ];
  return () => themeCleanups.forEach((cleanup) => cleanup());
}
