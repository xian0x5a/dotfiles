# t3code

[T3 Code](https://t3.codes) is a desktop, web, and mobile control surface for local coding agents (Claude Code, Codex, OpenCode, and others).

## What this package does

- Installs the desktop app: the official AppImage for the host CPU (`cpu_arch`: x86_64 or arm64) on Linux, the `t3-code` cask on macOS.
- On Linux the AppImage lands at `~/Applications/t3code.AppImage` with a desktop entry, icons, and a `~/.local/bin/t3code` link (see `scripts/install_appimage.sh`). The app's updater checks every few minutes and replaces that file in place with delta downloads, so dotman only installs it once.
- Upstream has renamed the release asset before (`T3-Code-<version>-x86_64.AppImage` until 0.1.12, `T3-Code-x86_64.AppImage` since 0.1.13), so `scripts/latest_appimage_url.sh` reads the current file name from the release's per-arch manifest (`latest-linux.yml` or `latest-linux-arm64.yml`), the manifest the app itself updates from.
- The AUR `t3code-bin` was rejected: it is current, but it unpacks the AppImage into `/opt`, which turns off the in-app updater and remote "Update server" from other clients, leaving updates to whenever pacman runs.
- The `t3` CLI comes from the desktop app: Settings → `t3` command → Install links `t3` to `~/.t3/bin/t3`, a launcher the app rewrites on each start to run its bundled server. It stays at the app's version and updates with it, including through remote "Update server". Only one `t3` can come first on PATH, and the button refuses while another one does.
- The standalone CLI (`curl … | sh`, unpacked into `~/.t3/runtime/versions` and linked at `~/.local/bin/t3`) is for headless hosts only. Run it there as `t3 service install` so remote updates work. On a desktop it duplicates the app and drifts from the app's version while sharing the same `~/.t3` database.

## Tracked config

All under `~/.t3/userdata/` (the `T3CODE_HOME` default):

- `settings.json` — server settings. Stored sparse: only values that differ from defaults. Secrets (provider API keys, tokens) live in `secrets/`, not here. Per-machine keys are filtered out (see `server_settings_selectors`): the legacy-migration marker `projectSettingsFolded`, per-project overrides keyed by locally generated project ids, device onboarding/hosts, and the model picks (`defaultModelSelection`, `textGenerationModelSelection`, `providerModelPreferences`), which churn with day-to-day model choice.
  - `requireConnectDeviceApproval` is synced on purpose: T3 Connect device approval is a per-host setting, so syncing it makes every host require approval before a new phone, tablet, or computer can reach it.
  - `providerModelPreferences` and `favorites` live here: the model picker and orchestration read them from server settings, and the app adds a preferences entry per provider instance as instances appear. Hidden models and model order are curated in the picker, so both stay live-local.
  - The `dsh` provider instance runs DeepSeek Harness through T3's ACP driver (`acpRegistry`, source `local`) as `dsh --profile acp`. Launch arguments (`commandArgs`) have no field in the settings form, so they live only in this file. Models and credentials come from DSH's home patch (see `deepseek-harness`).
  - The `claudeLean` provider instance is a second Claude instance (driver `claudeAgent`) whose `launchArgs` pass `--system-prompt-file ~/.claude/system-prompt.md`, the lean replacement prompt from the `claude` package. The default Claude instance has no entry here, so it runs Claude Code's built-in prompt: T3 Code creates the default instance of a driver implicitly and stores an entry for it only when it differs from the defaults.
  - `textGenerators` registers `llama-swap` (`https://llama.<vars.services.domain>/v1`, OpenAI-compatible, empty `apiKey`) when `vars.services.domain` is set in dotman's private `local.toml`, so T3 Code can run thread titles and other short text generation directly over HTTP against local models (such as the `cpu-aux` alias in `services/llama-swap/config.yaml`) without spawning a coding agent. Omitted automatically on hosts without `vars.services.domain`.
  - `mcpServers` are MCP servers T3 Code hands to every agent it launches, whatever the harness; agents started outside T3 Code don't get them. Settings → Agents → Tools edits them, but that page only shows while `mcpGatewayEnabled` (Settings → Labs → MCP gateway) is on. The gateway also routes HTTP servers through T3 Code, which holds their sign-ins.
  - `agent-workspace-linux` must keep that exact name here: pi also registers it under that name (so its hidden-tool filter merges with T3's entry), and Claude keeps `mcp__agent-workspace-linux__workspace_*` rules in `~/.claude/settings.json` `permissions.deny` while leaving `~/.claude.json` `mcpServers` empty. T3's entry has no tool filter of its own, so under any other name those tools would come back in Claude and pi. Antigravity's `~/.gemini/config/mcp_config.json` is intentionally left empty (a non-empty global MCP config makes T3 Code disable Antigravity for text generation), so inside T3 Code Antigravity gets `agent-workspace-linux` solely from this entry without `disabledTools`. On macOS the server's command doesn't exist, so the server fails to start and the rest of the session runs without it.
- `client-settings.json` — device preferences such as appearance and confirmations. Written in full, so pulls include defaults. Per-machine state, favorite models, and provider model preferences are filtered out (see `client_settings_selectors`). The `providerModelPreferences` and `favorites` fields there are the pre-migration home of those settings: the app writes their defaults (`{}`, `[]`) and reads them only as a fallback and one-time migration source into server settings, so they come back on every client write and would otherwise re-enter the repo on each pull.
- `keybindings.json` — keybinding rules. T3 Code writes its defaults on first start and appends new ones on later starts, so pulls include defaults.
- `themes/gruvbox-material.json` — Gruvbox Material dark theme, matching the active Ghostty theme (`Gruvbox Material Dark` plus its cursor override). Seeds `canvas` and `accent`, and overrides text, status, and terminal colors; T3 Code derives the rest. Select it under Settings → Appearance.

Repo sources start absent; dotman plans no change while both sides are missing. After the app writes a file, capture it with `dotman pull`.

## Not tracked

- `desktop-settings.json` — window bounds, WSL, update channel; mostly machine state.
- `secrets/`, `state.sqlite`, `attachments/`, `logs/`, `environment-id`, `anonymous-id`, `server-runtime.json`, `saved-environments.json`, other files in `themes/`.
- `~/.t3/worktrees` and `~/.t3/caches`.
