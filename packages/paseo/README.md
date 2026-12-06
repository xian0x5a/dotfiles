# paseo

[Paseo](https://paseo.sh) runs Claude Code, Codex, and OpenCode agents behind one daemon that desktop and mobile clients connect to.

## What this package does

- Installs the desktop app, which upstream recommends: the official AppImage for the host CPU (`cpu_arch`) on Linux (upstream ships x86_64 only), the `paseo` cask on macOS.
- On Linux the AppImage lands at `~/Applications/Paseo.AppImage` with a desktop entry and icons (see `scripts/install_appimage.sh`). Paseo's own updater replaces that file in place with delta downloads, so dotman only installs it once; you confirm each update in the app.
- AUR builds were rejected: the `.deb` repacks keep an updater that runs `dpkg` behind pacman, and `paseo-bin` lags upstream by days.
- The desktop build bundles a matching `paseo` CLI and starts its own daemon, so there is no separate npm install. On Linux, track `linux/paseo` to get the `paseo` command (see [Linux CLI](#linux-cli)).
- Tracks `~/.paseo/config.json` and the plugin set, plugin settings, and local plugins (see [Plugins](#plugins)). The rest of `~/.paseo` is daemon identity (`daemon-keypair.json`, `server-id`, `push-tokens.json`, `cli-client-id`), plugin checkouts and data, runtime state, and logs.
- The app and `paseo daemon config set` rewrite `config.json`, so capture changes with `dotman pull`. Keep secrets out of it: set a daemon password through `PASEO_PASSWORD`, not the file.

## Settings that touch other managed files

Leave these off unless the change goes through the owning package:

- `enableTerminalAgentHooks` rewrites `~/.claude/settings.json`, `~/.codex/hooks.json`, and adds an OpenCode plugin.
- Installing Paseo skills copies `paseo-*` into `~/.agents/skills`, `~/.claude/skills`, and `~/.codex/skills`, and the daemon re-syncs them on every start.
- The "Command line" switch under Settings → Integrations symlinks `paseo` into `~/.local/bin`, and adds that directory to your shell rc file when it is not on PATH. Not needed, and on Linux harmful: it replaces the `linux/paseo` wrapper with a link to the AppImage, which brings back the extra windows.

## Linux CLI

`linux/paseo` installs `~/.local/bin/paseo`, a short wrapper that runs the official CLI script (`resources/bin/paseo`) from the AppImage mount of the running daemon, and the AppImage itself when no daemon runs. Upstream links `paseo` to the AppImage itself, which starts the desktop app first, and the app treats any existing absolute directory argument as a project to open. So `paseo project create /abs/dir` never runs: with the app open it opens a new window and exits 0.

Inside an AppImage the CLI script has no fixed path: it exists only under a mount the runtime creates on each launch and removes once no process holds its keepalive pipe. The daemon's supervisor holds that pipe, so its mount lasts as long as the daemon runs. The wrapper uses `PASEO_CLI`, which processes the daemon starts inherit, and otherwise finds the daemon through `$PASEO_HOME/paseo.pid` (`~/.paseo` by default). It reads only that home, so set `PASEO_HOME` rather than passing `--home` to reach another one.

With no daemon, the wrapper refuses `paseo start`, `paseo daemon start` and `paseo onboard`, because the daemon they leave running would never update. The app connects to whatever daemon is running, but on an update or a version mismatch it replaces only a daemon it started itself; a CLI-started daemon stays on its old version until `paseo daemon stop` and the app starts a new one. The app starts its daemon only when it launches, and the `niri` package launches it at login without focus. `linux/paseo` also syncs the app's `desktop-settings.json` with "Keep daemon running after quit" on, so closing the window keeps the daemon; if the daemon stops while the app is open, restart the app.

Every other command with no daemon goes to the AppImage as a fresh launch, as upstream's link does: a command with an absolute directory argument starts the app on that project instead of running, and the app's log lines come first on stdout, so don't parse that output. Upstream's fix for the window bug (getpaseo/paseo#12160) keeps the AppImage as the CLI entry, which boots Electron on every call, about 1 to 2 seconds more than the wrapper, so the wrapper stays after that fix.

`paseo .` and `paseo <dir>` look for the app at `/usr/bin/Paseo`, `/opt/Paseo/Paseo`, or `~/Applications/Paseo.AppImage`, which is why the file keeps upstream's capital P.

## Plugins

`pluginsEnabled` is on by choice. Plugins run as trusted, unsandboxed code inside the daemon, so install only code you have read.

State lives in `PASEO_HOME`, which defaults to `~/.paseo`.

A lock file lists which plugins to install, and push installs them through the official CLI rather than copying plugin code.

- `files/paseo/plugins.lock.toml` lists each plugin's ID, `paseo plugin install` source, and `enabled` state. Pull regenerates it from `config.json` and `plugins/sources.json`, the way upstream derives a plugin's source, with credentials removed from Git URLs; never edit it by hand.
- Pull writes the pulling machine's whole plugin set, so it drops plugins only another machine has. Directory plugins outside `~/.local/share/paseo/plugins`, such as one you are developing, stay out of the lock: other machines don't have that path.
- Push runs `paseo plugin install <source> --id <id>` for each missing plugin, then `enable` or `disable` to match the lock. It does not pin versions: a new machine gets each plugin's latest release, and you update plugins in Paseo. Push leaves plugins missing from the lock alone. A plugin whose source changed fails the push; remove it with `paseo plugin remove <id>` and push again.
- Install, enable, and disable need the daemon and the `paseo` command. When plugins are pending and either is missing, a guard skips the plugin target and dotman shows why (`Guard skipped: the Paseo daemon is not running; ...`); open the Paseo app and push again. A fresh machine always needs that second push: the app has never run, and on Linux `linux/paseo`, which installs the command, runs after this package.
- `config.json`'s `plugins` entries stay local: they record this machine's install paths.
- `files/paseo/plugin-settings` mirrors `~/.paseo/plugin-settings`, the values set on each plugin's settings pages. Paseo has no secret field type, so a plugin that keeps a token there would publish it in this public repo; check new files before committing.
- `files/local/share/paseo/plugins` holds plugins kept in this repo. Push copies them to `~/.local/share/paseo/plugins`, and the lock installs them from that copy, so they work wherever the repo is checked out.

### Gruvbox Material theme

`files/local/share/paseo/plugins/gruvbox-material` is a local theme plugin. After a push on a new machine, select "Gruvbox Material Dark" under Settings, Appearance on each client: plugins cannot select a theme.

- The surfaces follow the Obsidian "Material Gruvbox" theme: a `#282828` main area, the same as Ghostty, framed by a darker `#1d2021` sidebar. Text and the accent come from Gruvbox Material.
- Paseo derives any surface a theme leaves unset by mixing the background with the text color, which turns cream Gruvbox text into muddy brown highlights. Set every surface color the theme API accepts.
- `background`, not `raised`, fills the main panes and the terminal; `raised` fills only cards, callouts and hovered rows. `surface3` fills the user message bubble along with pressed, hovered and selected states.
- The accent is green because Paseo's own warning colors are a fixed amber; a yellow accent reads as "needs attention".

To change a color, edit the plugin in the repo, push `main:paseo.d_local_share_paseo_plugins`, then run `paseo plugin reload gruvbox-material`.
