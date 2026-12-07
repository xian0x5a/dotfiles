---
name: journal
description: >
  The user's diary and a secondary memory for agents: short dated notes in the user's Obsidian vault, re-read by the user and searchable by agents that need prior context. Write one entry before the final response, without being asked, when the session leaves an insight, a decision with its reason, or a life event worth re-reading months later. Examples: a corrected belief, a non-obvious cause or tool behavior, a workflow change, a health, money or career event. Progress on ongoing work and results the project already records stay with the project; journal them only at a turning point.
---

# Journal

Agent-triggered: decide after meaningful work. If criteria pass, create one journal entry automatically. If not, do nothing.

## Journal directory

Discover current journal filesystem directory with the helper:

```bash
journal_dir="$(~/.agents/skills/journal/run.sh print-path)"
```

`print-path` reads the vault path from Obsidian's vault registry (`obsidian.json`), then appends `JOURNAL_VAULT_RELATIVE_DIR` (default: `Streams/Journals`). It fails if the registry has no single vault named `OBSIDIAN_JOURNAL_VAULT` (default: `knowledgebase`).

For memory recall/search, use normal file tools such as `rg`/`read` against `journal_dir`; do not create a new journal entry for recall.

Example:

```bash
journal_dir="$(~/.agents/skills/journal/run.sh print-path)"
rg "cache|journal_create|commitId" "$journal_dir"
```

## Signal filter

Skip trivial activity, routine updates, implementation noise, obvious facts, and low-signal thoughts.

Avoid self-referential journal noise. Log skill/workflow changes only when the change itself has future review value.

Create at most one journal entry for one meaningful outcome. If you already created one and later need to refine it, edit the returned path with normal file tools; do not create a second entry.

## Entry shape

Create:

- `Highlight`: short concrete proposition; say what changed, no vague titles like "Update" or "Progress". QuickAdd stores this as the note's first alias.
- `Importance`: number 1-3 for review value. Decimals allowed for fine-tuning exceptional cases. Default is 1 because most entries are routine; choose higher deliberately.
- `Journal`: body following the digest contract below.

Importance scale:

- `3` = must revisit; changed principle, workflow, identity, or future decisions
- `2` = useful review; reusable lesson, insight, or meaningful context
- `1` = routine/searchable memory; default for normal logs and captures

Decimals are allowed only when useful, e.g. `2.5` for stronger-than-normal review value without making it must-revisit.

Metadata safety: `Highlight`, `Importance`, and `Author` become frontmatter `aliases`, `importance`, and `author`. Use the helper instead of hand-writing journal files; it YAML-quotes string metadata before QuickAdd substitution so YAML-significant characters remain safe. Obsidian may later normalize safe quoted scalars back to unquoted YAML; that is OK if frontmatter still parses.

Journal is a digest, not a session record.

Capture the final intention, decisions, reusable facts, and lessons. Remove superseded reasoning, rejected options, repeated user instructions, and implementation details that are not needed to reuse the conclusion.

Write plain prose without bullets. Put each independent idea on its own physical line so later edits can target it precisely. Use blank lines between distinct themes.

When the entry records outside material (a post, an article, the user's own words), the body carries the source and its points, and your own take goes in Agent Comment callouts; load the `agent-note-comment` skill for its format.

The body is Markdown and must render correctly in Obsidian and common Markdown renderers.
In Obsidian, `#` followed by text in prose becomes a tag; escape it as `\#` (e.g. `\#6-#16`, `\#DB`) unless a tag is intended.
Wrap code, identifiers, keys, paths, commands, JSON, and error text in inline code (e.g. `$ref`, `#/$defs/x`, `<path>`); use a fenced block for multi-line snippets.
Use `$…$` / `$$…$$` only for intentional math; a literal `$` in prose goes in inline code or is escaped as `\$`.

Each entry must preserve its essential meaning inline. Do not rely on temporary files, scratch directories, local-only paths, external session artifacts, or "see file X" references for essential meaning. References are allowed only to durable notes/files inside the vault, or when a path itself is the durable subject of the memory.

## Author

Pass `--author` explicitly; the helper does not detect it. The Agent Journal template writes it into the note during creation.

Format: `agent-<model>-<reasoning>`

- `<model>`: model id without provider prefix (`deepseek-v4-pro`, not `deepseek/deepseek-v4-pro`)
- `<reasoning>`: the current reasoning level (`high`, `medium`, ...)

Never guess; omit unknown parts rather than invent them. Example: `agent-deepseek-v4-pro-high`. The harness goes in `sessions`, not here.

## Sessions

The helper fills frontmatter `sessions` from the environment with one `<source>:<id>` item per source it finds: the agent harness (`claude`, `codex`, `pi`, `dsh`, `antigravity`) and the host app (`t3-code`).

To recover reasoning an entry left out, follow its `sessions`. A harness id appears in the paths of that session's transcript files (`rg --files ~/.claude/projects ~/.codex/sessions ~/.codex/archived_sessions ~/.pi/agent/sessions ~/.dsh/sessions ~/.gemini/antigravity-cli | rg <id>`; an `antigravity` transcript is a SQLite `.db`); a Claude subagent shares its parent's id, and its own transcript sits under that session's `subagents/` folder. A `t3-code` id is a T3 Code thread (`t3_thread_read`). Transcripts stay on the machine that ran the session and expire, so the entry body still has to stand alone.

## Create

Run the helper with journal body on stdin. No positional body argument exists.

```bash
~/.agents/skills/journal/run.sh create --highlight "<Highlight>" --importance 2 --author "agent-deepseek-v4-pro-high" <<'EOF'
<Journal>
EOF
```

QuickAdd's non-opening `Agent Journal` choice owns note creation and the vault's journal-day boundary. Its dedicated template writes agent metadata during creation. The helper validates `--importance` as a number from 1 to 3, defaults to `1`, then prints the created path so later refinement can use normal file tools.

Path return rule: `create` prints the full absolute path of the created journal file.

Retry rule: exit status `3` means the entry was not created (usually another agent took the same millisecond name); rerun the same `create` command. Other non-zero statuses are real errors.
