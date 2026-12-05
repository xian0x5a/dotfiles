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

// Medium: the workspace gets bg0 to match Ghostty's background. The sidebar sits one
// step lighter (bg1) so the reading area is the darkest surface: a darker sidebar
// beside it made bg0 read as gray and the text look less crisp, while a sidebar equal
// to the workspace made the window flat. Surfaces and sidebar states left unset are
// derived by mixing the background with the cream foreground, which turns muddy
// brown, so every one is set from the palette.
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
  sidebar: "#32302f", // bg1
  sidebarHover: "#3a3735", // bg_statusline2
  sidebarSelected: "#45403d", // bg3
  ring: "#7c6f64", // grey0, Ghostty's bright black
};

// Hard: bg0 frames the window and the workspace gets bg1, which equals Ghostty's
// medium background. Paseo derives the remaining surfaces.
const hardColors = {
  ...foregroundColors,
  background: "#1d2021", // bg0
  raised: "#282828", // bg1
  control: "#3c3836", // bg3
  border: "#3c3836", // bg3
  ring: "#928374", // grey1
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
