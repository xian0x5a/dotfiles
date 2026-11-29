---
name: anti-ai-writing-style
description: Make prose less identifiable as AI-written and reduce statistical detector signals by anchoring on the user's raw request, lowering clause compression, grounding claims in receipts, and running a heterogeneous rewrite pass (prefer deepseek-flash) on long-form pieces. Use when drafting, rewriting, or reviewing posts, notes, essays, comments, and social media.
metadata:
  version: 0.2
  short-description: Anti-AI prose rules and heterogeneous rewrite workflow
  audience: Writing and editing
  scope: Style, structure, credibility, burstiness, and rewrite workflow
---

# Anti-AI Writing Style

Address two separate failure modes: **AI-coded prose** (generic, template-shaped, unaccountable writing that readers distrust) and **model-smooth distributions** (uniform sentence length, packed multi-clause compression, and vendor token-sampling watermarks that statistical detectors catch).

Make text **accountable to a real situation**, never by adding fake typos, random lowercase, or forced slang.

## Workflow

Run all three steps for long-form writing (posts, essays, articles). For short replies (1–5 sentences), run Steps 1 and 3 inline and skip Step 2.

1. **Fact draft (lead model):** Anchor on the user's raw request and conversation messages—their real motive, rough phrasing, and sequence—without asking them to write extra seed text. Build claims up the evidence ladder and verify every number, link, command, quote, and privacy boundary.
   - *Done when:* every claim traces to an artifact, source, or user statement, and the user's real sequence shapes the draft.
2. **Heterogeneous rewrite pass (prefer `deepseek-flash`):** Hand the draft to a different, non-watermarked model family—prefer `deepseek-flash`—to break the lead model's token distribution and strip vendor statistical watermarks. Pass the fact draft, the user's raw request phrasing, 1–2 short human-written excerpts by the user if available in the workspace (as rhythm anchors), the rules below, and any active voice skill. Guardrail: preserve every fact, number, link, quote, and technical claim; change only structure, rhythm, and wording. If no alternate model is reachable, apply the rules directly and note the skip.
   - *Done when:* the rewrite loosens packed clauses and varies rhythm without dropping facts.
3. **Fact-check diff (lead model):** Diff the rewrite against Step 1 and repair **only** factual drift, broken links, or constraint violations. Leave the looser wording and uneven rhythm intact; do not smooth the prose back into the lead model's cadence.
   - *Done when:* all facts and constraints match Step 1 with no re-polishing pass added.

## Anti-Compression & Burstiness

Clean technical prose still triggers detectors when every sentence is densely packed and evenly paced.

- **Unpack stacked clauses:** Split sentences that stack a colon explanation, a `not X, but Y` pivot, and a trailing `while`/participle clause into two or three uneven sentences—without chopping every paragraph into robotic one-line fragments.
- **Vary sentence and paragraph length:** Mix blunt 4–7 word lines with longer 22–32 word spoken-cadence sentences, and keep paragraph lengths asymmetric (1 sentence beside 4–5 sentences).
- **Prefer everyday words over textbook phrasing:** Trade report-style wording (*"no measure of run-to-run variance"*, *"practical guard"*) for plain developer speech (*"I do not know if a second run would give the same score"*, *"easy workaround"*), while keeping technical terms exact.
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

## Before / After

- **AI-coded:** *"I tested three models on a real production bug. Model A showed much better architectural awareness and solved it in three messages. This made me realize benchmarks do not capture codebase reasoning."*
- **Grounded & unpacked:** *"I ran the models against a retry bug in our import worker. The real clue was not another null check. Cleanup was running before the second retry finished. Two models kept patching guards, while DeepSeek pointed at the lifecycle first. That is what I actually care about, not the benchmark score."*
