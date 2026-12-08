# Herdr

This package manages Herdr, reviewr, the
[herdr-nvim](https://github.com/jtnovellis/herdr-nvim) integration, and the
Herdr desktop app.

## Desktop app

The [Herdr app](https://github.com/herdrdev/herdr-app) (`herdr-app`) is a
separate product from the `herdr` TUI. It is a window client of herdr-core
(`hc`), which keeps terminals and agents running after the window closes. It
does not read `~/.config/herdr/config.toml`.

The `app_installed` probe runs upstream's installer only when `herdr-app` is
missing from `PATH`. The installer puts the app under the user's home and adds
a launcher entry. It also installs herdr-core when no core exists. After that,
the app updates itself (Settings → Updates). The AUR
`herdr-app-bin` package is not used because its root-owned `/usr/bin` install
blocks those updates.

The app's own config lives in `~/.config/herdr-app/`. This package tracks
`settings.json` (theme and fonts) and `themes/gruvbox-material.json`. The
`zoom` setting stays per-machine, so each display keeps its own scale. Keys are
left at the app defaults: once `keys.json` is edited, the app stops adding new
default shortcuts to it on upgrade. Most of the rest of that folder is
app-written state.

`terminal_scroll_speed` is 1/3 so a wheel notch scrolls one line, as the TUI's
`mouse_scroll_lines = 1` does. The setting multiplies a base the app does not
expose: a wheel notch is 3 lines on Linux and macOS, and a Linux touchpad moves
3× the finger distance. At 1/3 the Linux touchpad follows the fingers 1:1. A
macOS touchpad starts at 1×, so it moves a third of the finger distance; the
app has no separate touchpad setting. The long decimal is how the app writes
1/3 back, so app saves do not show up as drift. Programs that read the mouse,
such as agy, get one wheel event per notch and apply their own step.

`gruvbox-material` matches the Gruvbox Material palette of Ghostty, T3 Code
and Paseo. Its terminal colors are Ghostty's built-in `Gruvbox Material Dark`
plus the `#f1c2a6` cursor. Its surfaces follow the Paseo theme, with a darker
`#1d2021` frame around `#282828` panes. The community gruvbox themes use
classic Gruvbox instead.

A theme picked in the app (menu or `app.theme`) is a per-layout click stored
in untracked `layouts/.state/<layout>.json`, and it beats `settings.json`. If
the theme does not change after a push, pick it again:

```sh
herdr-app do app.theme --name gruvbox-material
```

## Neovim sidebar and file links

The `nvim_installed` probe installs herdr-nvim v0.2.3 when the plugin is
missing or disabled. An enabled installation is left alone; this is not an
automatic update check. Herdr runs the plugin's build step, which verifies a
release download's SHA-256 or builds with Cargo when no matching binary exists.
Requirements: Herdr 0.8.2+, Neovim 0.11+, and Rust 1.82+ for source builds.
Neovim itself is provided by the separate `nvim` package.

The sidebar loads the plugin's bundled Lua alongside the normal Neovim config.
No duplicate lazy.nvim installation is needed for sidebar use.

| Input | Action |
| --- | --- |
| Ctrl-click an OSC8 `file://` hyperlink | Open the file in the tab's Neovim sidebar |
| `prefix+e` | Focus the sidebar, or hide it when already focused |
| `prefix+f` | Pick a file from agent output or the repository |
| `prefix+shift+e` | Edit pane scrollback |

`prefix` is Herdr's configured prefix key. Plain file text is not necessarily
a hyperlink. Shift-Ctrl-click uses the outer terminal's opener instead and
does not use this plugin. No `xdg-open` or MIME association changes are needed
for the Herdr plugin route.

The sidebar uses a per-tab headless Neovim daemon. Hiding it keeps buffers alive;
closing the tab saves modified buffers before stopping the daemon by default.
Inside the sidebar, `:q` detaches and `:qa` quits the daemon.

## Install and maintain

Run the normal user-driven `dotman push herdr` to apply the package. For an
immediate native plugin installation without syncing other Herdr configuration:

```sh
herdr plugin install jtnovellis/herdr-nvim --ref v0.2.3 --yes
herdr plugin action invoke setup-keys --plugin herdr-nvim
```

The upstream `setup-keys` action backs up the live config, preserves conflicting
bindings, and reloads it. The same bindings are tracked in this package; normal
dotman pushes do not need that action.

For an update, choose a reviewed release, update the hook's `--ref`, and run
the corresponding native install command explicitly. The missing-only probe
will not update an already enabled plugin. Restart existing sidebar daemons
after saving their buffers so the new bundled Lua is loaded.

Checks:

```sh
herdr config check
herdr plugin list
herdr plugin action list --plugin herdr-nvim
herdr plugin log list --plugin herdr-nvim
```

Within the sidebar, use `:checkhealth herdr-nvim` for integration diagnostics.
