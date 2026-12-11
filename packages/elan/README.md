# elan

Installs [elan](https://github.com/leanprover/elan), the Lean toolchain
manager, standalone into `~/.elan` with the upstream installer. That is
Lean's recommended install, and it differs from the Rust setup on Arch on
purpose: rustup comes from Arch's official repos, while elan is only on the
AUR, whose packages hand-list the proxy links and miss newer ones such as
`lean-beam` (added in elan 4.3). The shell package puts `~/.elan/bin` on
`PATH`, and Topgrade's elan step self-updates elan.

## No default toolchain

Each Lean project pins its toolchain in `lean-toolchain`, and elan downloads it
on first use. elan never deletes toolchains on its own, and a default `stable`
would keep every release it resolves to (about 580 MB compressed each), so the
install sets no default. Outside a project, name the toolchain explicitly:

```sh
lake +stable new my_project
```

To prune toolchains that no known project uses, preview and then delete:

```sh
elan toolchain gc
elan toolchain gc --delete
```

A project counts as known only after elan has run inside it once.

## Agent workflows (Lean Beam)

Lean 4.36+ toolchains bundle [Lean Beam](https://github.com/leanprover/lean-beam),
providing `lean-beam` (CLI) and `lean-beam-mcp` (MCP) through elan's proxies in
`~/.elan/bin`. The shared `lean-beam` skill is managed in the `agents` package
(`npx skills`), covering speculative probes, branching handles, and zero-build
module checkpoints for both CLI and MCP.

`lean-beam-mcp` is intentionally not registered globally: this setup leaves
elan with no default toolchain, and keeping it opt-in avoids starting a Lean
MCP server in non-Lean sessions. Register it inside a Lean 4.36+ project when
needed—for example, in Claude Code:

```sh
claude mcp add -s project lean-beam -- lean-beam-mcp
```

Use `-s local` instead in repositories where you do not want to write `.mcp.json`.
Inside a project whose `lean-toolchain` pins Lean 4.36+, elan routes
`lean-beam-mcp` to that toolchain's bundled server with the default `full`
toolset (including branching handles); append `--toolset core` for the smaller
authoring toolset. Do not run `lean-beam serve` (CLI) and `lean-beam-mcp`
against the same project simultaneously, because their session caches are
separate.

## Selection

The `toolchain/lean` group is opt-in rather than part of `unix/base`. Track it
on a host with:

```sh
dotman track main:toolchain/lean@<host profile>
```
