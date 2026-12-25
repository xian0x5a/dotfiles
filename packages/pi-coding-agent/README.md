# Pi coding agent

## MCP servers

Pi has built-in MCP support (`builtin:mcp`); no extension package is needed.
See the upstream [MCP docs](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md).

Global server definitions live in `~/.pi/agent/mcp.json` under `mcpServers` and
are tracked here. Trusted projects can add or override servers in `.pi/mcp.json`.
Manage servers with `pi mcp add` or file edits. Keep credentials out of the file:
use `${ENV_VAR}` references, `!command` values, or OAuth sign-in.

- `/mcp` inspects connections, signs in, and changes exposure or enabled state.
- `/reload` picks up config edited outside the session; `pi mcp list` validates it.
- Exposure: the model reaches non-`direct` tools through `codemode` scripts or
  `tool_search`. This config enables `codemode` by default (`defaultTools`).

`agent-workspace-linux` keeps the default exposure, so its tools stay out of
the prompt until a codemode script looks them up. Its `workspace_open_browser` and
`workspace_browser_*` tools are `hidden`: web tasks go to the `browser` skill, as
in Claude Code (`permissions.deny`) and Antigravity (`disabledTools`).

OAuth tokens (`mcp-auth.json`) and the server log (`mcp.log*`) stay untracked.

## Local models

`models.json` adds the `llama-swap` provider when `vars.services.domain` is set
in dotman's private `local.toml`: the home server's llama-swap (`services` repo),
reachable on the LAN at `llama.<vars.services.domain>`. The
`apiKey` is a placeholder; Pi hides a provider without one, and llama-swap ignores it.

`qwen4-35b` choices that the JSON cannot explain:

- `thinkingLevelMap.off` is `"off"` because Pi sends no `reasoning_effort` for
  off, and Qwen4's chat template then defaults to `high`. The template accepts
  only `off`, `low`, `high` and `xhigh`, so the map hides `minimal` and `medium`.
- Images resize to at most 1568 px: the server encodes images on the CPU, and a
  2000 px screenshot (Pi's default limit) takes about 10 s and 2,100 tokens.
