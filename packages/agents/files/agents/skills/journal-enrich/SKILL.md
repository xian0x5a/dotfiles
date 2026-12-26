---
name: journal-enrich
description: Enrich a rough journal draft with verified links, signal-tight details, wording/title fixes, and an Agent Comment.
argument-hint: "[journal path or search hint; defaults to latest user draft]"
disable-model-invocation: true
---

Turn a quick, shorthand user journal draft into a factual, linked, self-contained entry while preserving the user's thesis and voice.

## Steps

1. **Locate the target journal and vault context**
   - Resolve the journal directory via `journal_dir="$(~/.agents/skills/journal/run.sh print-path)"` and derive `vault_root="$(dirname "$(dirname "$journal_dir")")"`.
   - If the user supplied a path, filename, or topic hint, read that note. Otherwise pick the newest note in `$journal_dir` whose frontmatter has no `author:` field (a user draft; fall back to the newest note if all carry `author:`).
   - When running outside `$vault_root`, read `$vault_root/AGENTS.md` so vault conventions stay in effect.

2. **Verify every reference and claim against primary sources**
   - Extract every person, org, model/version, tool/skill, benchmark, external post, past experiment, and sweeping claim (`all`, `official`, causal attribution) in the draft.
   - Search `$vault_root` (`Records/`, `Streams/Journals/`, `Effects/`) for existing concept notes, people notes, and prior experiment logs to link.
   - Verify external facts and local-project claims against primary sources (original posts, official docs/releases, local repo code/docs/logs) rather than trusting memory or stale summaries.
   - When an older vault note conflicts with the draft's claim, verify which one matches primary evidence before changing the user's attribution; if evidence is inconclusive, keep the user's claim and flag the discrepancy in the final summary.

3. **Edit the journal in place**
   - **Preserve thesis and voice**: keep the user's stance, argument arc, and plain-prose voice; sharpen precision rather than rewriting into a different essay.
   - **Fix title (`aliases`) and wording**: tighten `aliases` to reflect the actual premise and scope; correct misnamed people, roles, tools, models, typos, causal attributions, and over-broad absolutes.
   - **Add links**: link existing vault notes with wikilinks (`[[Concept]]`, and concise display aliases for timestamped journals such as `[[2026-12-24-023030602|short label]]`); link external primary sources inline with standard Markdown links.
   - **Keep details signal-tight**: add only the specific names, versions, or numbers that directly carry the argument. Leave full tables, setup caveats, background dates, and side branches inside the linked notes.
   - **Match Obsidian journal formatting**: plain prose without bullets, one independent sentence per physical line, blank lines between themes, half-width punctuation, inline code for identifiers/metrics/paths, escaped prose `#` (`\#`) and literal `$` (`\$`). Keep frontmatter YAML-safe and leave `author:` absent on user-authored entries.
   - Keep edits scoped to the target journal; if verification exposes stale errors in older notes or code repos, note them in the reply instead of editing them unasked.

4. **Append an Agent Comment (unless the user opts out)**
   - Load the `agent-note-comment` skill and follow its exact callout format and `_By:_` identity convention.
   - Add genuine independent value at the end of the note: counter-examples, alternative mechanisms, missing evidence, or connections to other vault notes. State conclusions directly without repeating figures already in the body.

5. **Report back concisely**
   - Link the edited journal file by absolute path.
   - Summarize: (1) title, wording, and factual fixes with reasons; (2) internal/external links and key details added; (3) any unverified points, conflicts with older notes, or follow-ups noticed.
