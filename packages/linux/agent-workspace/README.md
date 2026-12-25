# agent-workspace-linux

[agent-workspace-linux](https://github.com/agent-sh/agent-workspace-linux) gives agents a private, hidden desktop for driving GUI apps. This package installs it from npm with the host packages its KWin backend needs, a PATH wrapper, and a saved `kwin` profile. Web tasks stay with the `browser` skill; this tool is for desktop apps.

## Pieces in other packages

- `nodejs`: `~/.npmrc` lists `@agent-sh/agent-workspace-linux` in `allow-scripts`. npm 12 blocks the install scripts of unlisted packages, and this package's postinstall is what downloads and checksums the native binary.
- `pi-coding-agent` and `t3code`: register the MCP server as `agent-workspace-linux mcp`. `pi-coding-agent` hides the workspace browser tools (`workspace_open_browser`, `workspace_browser_*`) and loads tools on demand via codemode; `claude` keeps matching `permissions.deny` rules in `~/.claude/settings.json` for sessions launched by T3 Code while leaving `~/.claude.json` `mcpServers` empty; `antigravity` keeps `~/.gemini/config/mcp_config.json` empty so T3 Code keeps it eligible for text generation.
- `niri`: a window rule keeps the viewer (`agent-workspace-linux-viewer`) from taking focus when a workspace starts.

These registrations are in shared packages, so a macOS host also gets them, and its agents report the server as failing to start.

## The wrapper

`~/.local/bin/agent-workspace-linux` comes before `~/.npm/bin` on PATH. It unsets `QT_QPA_PLATFORMTHEME` and `QT_STYLE_OVERRIDE`, then runs the npm binary. The niri session exports `QT_QPA_PLATFORMTHEME=gtk3`. The tool clears `DISPLAY` and `WAYLAND_DISPLAY` before it starts its private `kwin_wayland --virtual`, so KWin's GTK platform theme plugin finds no display and aborts (`Gtk-WARNING: cannot open display:`). Fixing it on PATH covers the shell and every MCP client without per-client env, and `npm update -g` leaves it alone.

## The kwin profile

Workspaces run on X11 (Xvfb + Openbox, no GPU) unless the call or a saved profile names a backend, and the tool has no setting for the default. The `kwin` profile selects the KWin backend, which uses a GPU render node. Agents find it through `profile_list` and open it with `workspace_open_profile`. `profiles.json` also stores profiles agents save, so only this profile is synced: `scripts/kwin_profile.sh` compares it with `profile get kwin` and writes it with `profile put --replace`.

## No bundled skill

The upstream repo ships an `agent-workspace-linux` skill, but it is not installed. Its description claims web, browser and shopping automation and its workflow starts with `workspace_open_browser`, so agents would pick it over the `browser` skill for web tasks and then hit the hidden tools or start Chrome through `workspace_launch_app`. The MCP server's own instructions already cover the workflow, and pi's `description` names the boundary.

Check readiness with `agent-workspace-linux doctor` (`ready_for_kwin_workspace`).
