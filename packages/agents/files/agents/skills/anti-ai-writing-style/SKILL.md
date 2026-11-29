---
name: anti-ai-writing-style
description: Make prose less identifiable as AI-written and reduce statistical detector signals by anchoring on the user's raw request, lowering clause compression, grounding claims in receipts, and running a DeepSeek rewrite pass on long-form pieces. Use when drafting, rewriting, or reviewing posts, notes, essays, comments, and social media.
metadata:
  version: 0.2
  short-description: Anti-AI prose rules and DeepSeek rewrite workflow
  audience: Writing and editing
  scope: Style, structure, credibility, burstiness, and rewrite workflow
---

# Anti-AI Writing Style

Target two failure modes separately: **AI-coded prose** (generic, template-shaped, unaccountable writing that human readers distrust) and **model-smooth distributions** (uniform sentence length, packed multi-clause compression, and vendor token-sampling watermarks that statistical detectors like GPTZero catch).

Make text **accountable to a real situation**, never by adding fake typos, random lowercase, or forced slang.

## Workflow

Use the full 3-step pipeline for long-form writing (blog posts, essays, articles, newsletters). For short replies or comments (1–5 sentences), run Steps 1 and 3 inline and skip Step 2.

### Step 1: Fact Draft Anchored on the User's Request (Lead Model)

1. Extract the **user-request seed** directly from the user's prompt and prior messages in the conversation: their exact motive, phrasing, rough causal sequence, and blunt reactions. Do not ask the user to write extra seed paragraphs; ask only if a required fact is missing.
2. Build the draft on the **evidence ladder** below (artifacts and events before interpretation; broad claims last).
3. Nail every number, version, link, command, quote, and privacy boundary first. Preserve the user's sequence of thought instead of forcing a textbook case-study arc.

Completion criterion: every claim in the draft traces to an observed artifact, verified source, or explicit user statement, and the user's real motive/sequence appears in the draft.

### Step 2: Heterogeneous Rewrite Pass (DeepSeek)

Hand the Step 1 draft to **DeepSeek** (prefer `DeepSeek-V4.1-Flash` / `deepseek/deepseek-flash` via `delegate_task` on `pi`/`dsh`, or CLI `pi -p --model deepseek/deepseek-flash` when outside T3). Switching to a different, non-watermarked model family breaks the lead model's token distribution and strips vendor statistical watermarks (such as SynthID-Text or Claude watermarks).

Pass the DeepSeek rewriter:
- the Step 1 fact draft,
- the user's raw request phrasing (seed to keep grounded in),
- 1–2 short excerpts of the user's own human-written posts if present in the repo (as rhythm anchors, not phrasing to copy),
- the **Anti-Compression** and **Prose Rules** below (plus any active voice skill such as `personal-writing-style`),
- one hard guardrail: keep every number, version, link, command, quote, and factual boundary identical; change only sentence structure, rhythm, and word choice.

If DeepSeek is unavailable in the current environment, apply the Anti-Compression and Prose Rules directly and note that the heterogeneous rewrite pass was skipped.

Completion criterion: DeepSeek returns a full rewrite that loosens packed clauses and varies sentence/paragraph rhythm without dropping facts.

### Step 3: Fact-Check Diff (Lead Model)

Diff the Step 2 rewrite against the Step 1 draft. Fix **only** factual drift, altered numbers, broken links, privacy leaks, or broken formatting. Leave the looser phrasing and uneven rhythm alone—do not re-polish the prose back into the lead model's smooth cadence.

Completion criterion: every number, command, version, link, and technical claim matches Step 1, and no re-polishing pass was applied on top.

## Anti-Compression & Burstiness Rules

Modern detectors catch clean technical prose even with zero "AI slop" words when every sentence is densely packed and evenly paced.

- **Unpack stacked clauses:** Split sentences that combine a colon explanation, a `not X, but Y` pivot, and a trailing `while`/participle clause into two or three uneven sentences.
  - Packed: *"Passing `--print-timeout` is a practical guard for headless swarms: it does not fix the cause, but it caps the wait and exits with code 3 while the report is already on disk."*
  - Unpacked: *"For headless swarms, pass `--print-timeout`. It will not fix the hang, because the process is still stuck, but at least the CLI gives up with exit code 3 once the report is already written."*
- **Vary sentence and paragraph length deliberately:** Mix short 4–7 word verdicts with longer 22–32 word spoken-cadence sentences. Let paragraph lengths stay uneven (a single-sentence paragraph next to a 4–5 sentence block).
- **Prefer everyday phrasing over textbook precision:** Trade academic or report-style phrases (*"have no measure of run-to-run variance"*, *"practical guard"*) for how a developer talks out loud (*"I do not know if a second run would give the same score"*, *"the easiest workaround"*), while keeping technical terms exact.
- **Avoid slogan closers:** End sections on concrete facts, next actions, or plain verdicts instead of symmetrical aphorisms (*"Readability does not save a stale answer"*, *"that gap comes from the workflow, not the model"*).

## Structural & Credibility Rules

Replace each AI tell with its positive target:

1. **Template arc** (`Hook → context → comparison → insight → caveat → CTA`): Follow the real sequence of what happened, what failed first, and why you tried the next thing. Cut performative symmetry.
2. **Synthetic specificity** (unverifiable numbers like `4,200 lines`, `4x better`): Back numbers with receipts (file names, commands, exact errors, outputs, commit hashes, links), or soften/drop numbers that have no receipt.
3. **Credibility pre-padding** (`not sponsored`, `real production code`, `actual use case` before evidence): Earn trust through concrete details first; state constraints only when they change how to read the result.
4. **Fake balance** (`all models are good`, `not saying X is bad`): State the actual preference and the exact boundary where you still do not know.
5. **Generic abstraction** (`architectural awareness`, `deep reasoning`, `production-grade`): Name the concrete behavior observed (*"it noticed cleanup ran before the second retry finished"*).
6. **Engagement-bait endings** (`Curious what others think`, `Has anyone else noticed this?`): Stop at the conclusion or ask one narrow question only if you genuinely need a specific answer.
7. **Casual veneer on a robotic skeleton:** Change the skeleton (real sequence, real stakes, real constraints) instead of sprinkling slang or fake typos on top.

## Evidence Ladder

Start as high on the ladder as the material allows; avoid opening on rung 5 without lower-rung support.

1. **Direct artifact:** code, diff, prompt, command, output, log, screenshot, link
2. **Concrete event:** when, where, what broke, what changed
3. **Observed behavior:** what the tool or person actually did differently
4. **Interpretation:** why that difference mattered for the decision
5. **Broad claim:** scoped strictly to what rungs 1–4 support

## Before / After

**AI-coded:**
`I tested three models on a real production bug. Model A showed much better architectural awareness and solved it in three messages. This made me realize benchmarks do not capture codebase reasoning.`

**Grounded and unpacked:**
`I ran the models against a retry bug in our import worker. The real clue was not another null check. Cleanup was running before the second retry finished. Two models kept patching guards, while DeepSeek pointed at the lifecycle first. That is what I actually care about, not the benchmark score.`
