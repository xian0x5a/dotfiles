---
name: journal-enrich
description: Enrich a rough journal draft with verified links, signal-tight details, minimal factual fixes, and an Agent Comment while preserving the author's skeleton and style.
argument-hint: "[journal path or search hint; defaults to latest user draft]"
disable-model-invocation: true
---

Turn a quick, shorthand user journal draft into a factual, linked, self-contained entry whose sentences still read as the author's own.

## Steps

1. **Locate the target journal and vault context**
   - Resolve the journal directory via `journal_dir="$(~/.agents/skills/journal/run.sh print-path)"` and derive `vault_root="$(dirname "$(dirname "$journal_dir")")"`.
   - If the user supplied a path, filename, or topic hint, read that note. Otherwise pick the newest note in `$journal_dir` whose frontmatter has no `author:` field (a user draft; fall back to the newest note if all carry `author:`).
   - When running outside `$vault_root`, read `$vault_root/AGENTS.md` so vault conventions stay in effect.

2. **Verify every reference and claim against primary sources**
   - Extract every person, org, model/version, tool/skill, benchmark, external post, past experiment, and sweeping claim (`all`, `official`, causal attribution) in the draft.
   - Search `$vault_root` (`Records/`, `Streams/Journals/`, `Effects/`) for existing concept notes, people notes, and prior experiment logs to link.
   - Verify external facts and local-project claims against the actual primary text and data (original posts, full paper methods/tables rather than abstracts or search snippets alone, official docs/releases, local code/logs). Quote sources in their original language, explicitly noting unexpected original languages rather than substituting an unmarked translation.
   - When an older vault note conflicts with the draft's claim, verify which one matches primary evidence before changing the user's attribution; if evidence is inconclusive, keep the user's claim and flag the discrepancy in the final summary.

3. **Edit the journal in place — preserve the author's skeleton and style**
   - **Follow `anti-ai-writing-style` and `personal-writing-style`**: load both before editing and apply their editing principles directly (author's draft as ceiling and skeleton, polish-level matching, plain everyday wording, no slogan closers; skip the English blog-post isolated writer pipeline for journal notes).
   - **Keep the author's skeleton and quirks intact**: retain the author's own sentences, phrasing, idioms/slang, rhetorical order (including setup-to-punchline pacing), and surface habits (such as the draft's own CJK/ASCII spacing — keep Chinese and English/numbers unspaced when the draft writes them that way).
   - **Fix errors with minimal spans**: edit an author sentence only for factual errors, misnamed people/roles/tools/models, typos, wrong causal attributions, or over-broad absolutes, changing the smallest span that fixes the error while leaving the rest of the sentence intact.
   - **Tighten `aliases` in the author's vocabulary**: narrow over-broad titles to the actual premise and scope using plain words the author would use, without introducing jargon absent from the draft.
   - **Insert short, plain fills and links**: add only the specific names, versions, numbers, or links that directly carry the argument, written at the author's polish level beside or between author sentences. Link existing vault notes with wikilinks (`[[Concept]]`, and concise display aliases for timestamped journals such as `[[2026-12-24-023030602|short label]]`); link external primary sources inline with standard Markdown links. Leave full tables, setup caveats, background dates, and side branches inside the linked notes or the Agent Comment.
   - **Match Obsidian journal formatting**: plain prose without bullets, one independent sentence per physical line, blank lines between themes, half-width punctuation, inline code for identifiers/metrics/paths, escaped prose `#` (`\#`) and literal `$` (`\$`). Keep frontmatter YAML-safe and leave `author:` absent on user-authored entries.
   - Keep edits scoped to the target journal; if verification exposes stale errors in older notes or code repos, note them in the reply instead of editing them unasked.
   - *Done when:* every factual claim and link matches its verified primary source, every kept author idea still carries the author's skeleton and surface habits, and added fills match the draft's polish level.

4. **Append an Agent Comment (unless the user opts out)**
   - Load the `agent-note-comment` skill and follow its exact callout format and `_By:_` identity convention.
   - Add genuine independent value at the end of the note: counter-examples, alternative mechanisms, missing evidence, or connections to other vault notes. State conclusions directly in plain prose without repeating figures already in the body or ending on a slogan.

5. **Report back concisely**
   - Link the edited journal file by absolute path.
   - Summarize: (1) minimal title, wording, and factual fixes with reasons; (2) internal/external links and key details added; (3) any unverified points, conflicts with older notes, or follow-ups noticed.
