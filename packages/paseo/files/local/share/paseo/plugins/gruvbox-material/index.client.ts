import type { PluginClientContext } from "@getpaseo/plugin/client";

// Surfaces follow the Obsidian "Material Gruvbox" theme (AllJavi) used in the knowledge
// base: original Gruvbox backgrounds with the sainnhe/gruvbox-material foreground, so
// the main panes share Ghostty's #282828 and a darker sidebar frames them.
//
// Where Paseo (0.19) uses each color: `background` fills the main panes, toolbars and
// the terminal; `raised` fills cards, callouts and hovered rows; `control` fills pressed
// and hovered controls and is the terminal's black; `ring` is its bright black;
// `surface3` fills the user message bubble and pressed, hovered and selected states.
// Surfaces left unset are derived by mixing the background with the cream foreground,
// which turns muddy brown, so every one is set.
const gruvboxMaterialDark = {
  background: "#282828", // dark0
  raised: "#32302f", // dark0-soft
  control: "#3c3836", // dark1
  border: "#3c3836", // dark1
  surface3: "#3c3836", // dark1
  surface4: "#504945", // dark2
  sidebar: "#1d2021", // dark0-hard
  sidebarHover: "#282828", // dark0
  sidebarSelected: "#32302f", // dark0-soft
  foreground: "#d4be98", // material fg0
  // Paseo draws tool rows, sidebar items and file names in the muted color; grey2
  // keeps them quieter than the agent's prose.
  mutedForeground: "#a89984", // grey2
  ring: "#928374", // gray
  // Green, not the Gruvbox yellow: Paseo's fixed, unthemeable warning colors
  // (#c09664, #b37824) are amber, and a yellow accent reads as "needs attention".
  accent: "#a9b665", // material green
};

export default function contribute(client: PluginClientContext) {
  return client.addTheme({
    id: "gruvbox-material-dark",
    name: "Gruvbox Material Dark",
    appearance: "dark",
    colors: gruvboxMaterialDark,
  });
}
