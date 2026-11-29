---
name: anti-ai-writing-style
description: Make prose less identifiable as AI-written and reduce statistical detector signals by anchoring on the user's raw request, drafting bilingual Chinese-first with structure-preserving calque and basic-level words, lowering clause compression, grounding claims in receipts, and running a heterogeneous rewrite pass (prefer deepseek-flash) on long-form pieces. Use when drafting, rewriting, or reviewing posts, notes, essays, comments, and social media.
metadata:
  version: 0.3
  short-description: Anti-AI prose rules, Chinese-calque drafting, and heterogeneous rewrite workflow
  audience: Writing and editing
  scope: Style, structure, credibility, burstiness, calque, and rewrite workflow
---

# Anti-AI Writing Style

Address two separate failure modes: **AI-coded prose** (generic, template-shaped, unaccountable writing that readers distrust) and **model-smooth distributions** (uniform sentence length, packed multi-clause English compression, and vendor token-sampling watermarks that statistical detectors catch).

Make text **accountable to a real situation**, never by adding fake typos, broken grammar, or forced slang.

## Workflow

Run all three steps for long-form writing (posts, essays, articles). For short replies (1–5 sentences), run Steps 1 and 3 inline and skip Step 2.

1. **Fact draft (lead model):** Anchor on the user's raw request and conversation messages—their real motive, rough phrasing, and sequence—without asking them to write extra seed text. Build claims up the evidence ladder and verify every number, link, command, quote, and privacy boundary.
   - *For English long-form when the user thinks bilingually (Chinese/English):* draft the narrative directly in **colloquial Chinese with English mixed in** (Chinese as the body; keep technical names, commands, quotes, and fixed English labels such as `Lesson learned:` untranslated). Drafting directly in Chinese breaks English topic-sentence and subordinate-clause templates at the source; do not draft full English AI prose first and merely translate it.
   - *Done when:* every claim traces to an artifact, source, or user statement, and the user's real sequence shapes the draft.
2. **Heterogeneous calque rewrite (prefer `deepseek-flash`):** Hand the draft to a different, non-watermarked model family—prefer `deepseek-flash`—to break the lead model's token distribution and strip vendor statistical watermarks.
   - From a bilingual Chinese-first draft, produce English via **Structure-Preserving Calque** + **Basic-Level Words**: keep the Chinese topic-comment order, loose flowing clauses (parataxis), and everyday spoken verbs instead of polishing into idiomatic native editorial English. Fix only genuine grammar errors so the English stays clear and grammatical.
   - Pass the Step 1 draft, the user's raw request phrasing, 1–2 short human-written excerpts by the user if available in the workspace (as rhythm anchors), the rules below, and any active voice skill. Guardrail: preserve every fact, number, link, quote, and technical claim. If no alternate model is reachable, apply the rules directly and note the skip.
   - *Done when:* the rewrite preserves the looser structure and basic-level wording without dropping facts.
3. **Fact-check diff (lead model):** Diff the rewrite against Step 1 and repair **only** factual drift, broken links, genuine grammar bugs, or constraint violations. Leave the calqued phrasing and uneven rhythm intact; do not smooth the prose back into native-editor AI cadence.
   - *Done when:* all facts and constraints match Step 1 with no re-polishing pass added.

## Anti-Compression, Calque & Basic-Level Words

Clean technical prose still triggers detectors when every sentence is densely packed and locked into native-editor collocations.

- **Use basic-level everyday words:** Map abstract technical/report phrases back to plain spoken verbs (*"run-to-run variance"* → *"whether the score jumps around if I run it again"*; *"practical guard"* → *"a simple way to stop it from hanging forever"*; *"reconciled contradictions"* → *"checked the conflicting notes one by one"*), while keeping real technical terms exact.
- **Unpack stacked clauses:** Split sentences that stack a colon explanation, a `not X, but Y` pivot, and a trailing `while`/participle clause into looser flowing clauses—without chopping every paragraph into mechanical one-line fragments.
- **Vary sentence and paragraph length:** Mix short blunt lines with longer 22–35 word accumulating sentences, and keep paragraph lengths asymmetric.
- **Drop slogan closers:** End sections on concrete facts, next actions, or plain verdicts instead of symmetrical aphorisms (*"Readability does not save a stale answer"*).

## Structural & Credibility Rules

Replace each tell with its positive target:

- **Template arc** (`Hook → context → comparison → insight → caveat → CTA`): Follow the real sequence of what happened, what failed first, and why you tried the next thing.
- **Synthetic specificity** (unverifiable numbers): Back numbers with receipts (files, commands, errors, outputs, commits, links) or soften/drop them.
- **Credibility pre-padding** (`not sponsored`, `real production code` before evidence): Earn trust through specifics first; state constraints only when they change interpretation.
- **Fake balance** (`all models are good`, `not saying X is bad`): State the actual preference and the exact boundary you have not tested.
- **Generic abstraction** (`architectural awareness`, `deep reasoning`): Name the observed behavior (*"it noticed cleanup ran before the second retry finished"*).
- **Engagement-bait endings** (`Curious what others think`): Stop at the verdict, or ask one narrow question when you actually need a specific answer.
- **Casual veneer on a robotic skeleton:** Change the skeleton (real sequence, stakes, constraints) instead of sprinkling slang on top.

## Evidence Ladder

Start as high on the ladder as the material allows; avoid opening on rung 5 without lower-rung support.

1. **Direct artifact:** code, diff, prompt, command, output, log, screenshot, link
2. **Concrete event:** when, where, what broke, what changed
3. **Observed behavior:** what the tool or person actually did differently
4. **Interpretation:** why that difference mattered
5. **Broad claim:** scoped strictly to rungs 1–4
