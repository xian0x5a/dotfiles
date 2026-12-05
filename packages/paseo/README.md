# paseo

[Paseo](https://paseo.sh) runs Claude Code, Codex, and OpenCode agents behind one daemon that desktop and mobile clients connect to.

## What this package does

- Installs the desktop app, which upstream recommends: the official AppImage for the host CPU (`cpu_arch`) on Linux (upstream ships x86_64 only), the `paseo` cask on macOS.
- On Linux the AppImage lands at `~/Applications/Paseo.AppImage` with a desktop entry and icons (see `scripts/install_appimage.sh`). Paseo's own updater replaces that file in place with delta downloads, so dotman only installs it once; you confirm each update in the app.
- AUR builds were rejected: the `.deb` repacks keep an updater that runs `dpkg` behind pacman, and `paseo-bin` lags upstream by days.
- The desktop build bundles a matching `paseo` CLI and starts its own daemon, so there is no separate npm install. On Linux, track `linux/paseo` to get the `paseo` command (see [Linux CLI](#linux-cli)).
- Tracks `~/.paseo/config.json` and deploys the Gruvbox Material theme plugin (see below). The rest of `~/.paseo` is daemon identity (`daemon-keypair.json`, `server-id`, `push-tokens.json`, `cli-client-id`), runtime state, and logs.
- The app and `paseo daemon config set` rewrite `config.json`, so capture changes with `dotman pull`. Keep secrets out of it: set a daemon password through `PASEO_PASSWORD`, not the file.

## Settings that touch other managed files

Leave these off unless the change goes through the owning package:

- `enableTerminalAgentHooks` rewrites `~/.claude/settings.json`, `~/.codex/hooks.json`, and adds an OpenCode plugin.
- Installing Paseo skills copies `paseo-*` into `~/.agents/skills`, `~/.claude/skills`, and `~/.codex/skills`, and the daemon re-syncs them on every start.
- The app's "Install CLI" action symlinks into `~/.local/bin` and edits `~/.zshrc`. Not needed, and on Linux harmful: it replaces the `linux/paseo` wrapper with a link to the AppImage, which brings back the extra windows.

## Linux CLI

`linux/paseo` installs `~/.local/bin/paseo`, a wrapper that runs the CLI bundled in the AppImage. Upstream links `paseo` to the AppImage itself, which starts the desktop app first, and the app treats any existing absolute directory argument as a project to open. So `paseo project create /abs/dir` opens a new window in the running app and exits 0 without running the command.

The wrapper runs the bundled Electron as plain Node (`ELECTRON_RUN_AS_NODE=1`), the way `.deb` and macOS installs run the CLI. The AppImage runtime mounts the file for each call and unmounts it once no process holds its keepalive pipe, and Node does not pass that pipe to child processes. The wrapper therefore hands it to the daemon supervisor that `paseo daemon start` launches, so the daemon survives the command. Processes the daemon starts do not get the pipe, so terminals kept by `paseo daemon stop --keep-terminals` end with that supervisor. The daemon the desktop app manages does not have this limit.

`paseo .` and `paseo <dir>` look for the app at `/usr/bin/Paseo`, `/opt/Paseo/Paseo`, or `~/Applications/Paseo.AppImage`, which is why the file keeps upstream's capital P.

## Plugins

`pluginsEnabled` is on by choice. Plugins run as trusted, unsandboxed code inside the daemon, so install only code you have read.

State lives in `PASEO_HOME`, which defaults to `~/.paseo`.

### Gruvbox Material theme

`files/local/share/paseo/plugins/gruvbox-material` is a local theme plugin. Push copies it to `~/.local/share/paseo/plugins/gruvbox-material`, and the `plugins` entry in `config.json` points at that copy, so the entry works wherever the repo is checked out. The repo keeps the entry's path as `~/...`; push writes `$HOME`, and pull writes `~` back. After a push on a new machine, select "Gruvbox Material Dark" under Settings, Appearance on each client: plugins cannot select a theme.

- The surfaces follow the Obsidian "Material Gruvbox" theme: a `#282828` main area, the same as Ghostty, framed by a darker `#1d2021` sidebar. Text and the accent come from Gruvbox Material.
- Paseo derives any surface a theme leaves unset by mixing the background with the text color, which turns cream Gruvbox text into muddy brown highlights. Set every surface color the theme API accepts.
- `background`, not `raised`, fills the main panes and the terminal; `raised` fills only cards, callouts and hovered rows. `surface3` fills the user message bubble along with pressed, hovered and selected states.
- The accent is green because Paseo's own warning colors are a fixed amber; a yellow accent reads as "needs attention".

To change a color, edit the plugin in the repo, push `main:paseo.d_local_share_paseo_plugins_gruvbox_material`, then run `paseo plugin reload gruvbox-material`.
