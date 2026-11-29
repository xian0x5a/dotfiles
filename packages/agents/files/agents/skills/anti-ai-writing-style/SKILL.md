---
name: anti-ai-writing-style
description: Make agent-written sentences in a published post read as the author's, not AI's. Use when filling gaps in the author's own text, turning their notes or Chinese draft into a post or essay, choosing a writer model or pipeline, or reviewing such prose for AI tells. Short replies, comments, and PR or issue bodies need only personal-writing-style.
metadata:
  version: 1.0
  short-description: Register-matched fills inside the author's own text, with measured writer choice
  audience: Writing and editing
  scope: Who writes which sentences, writer prompt and call, review, fact check, structure
---

# Anti-AI Writing Style

Readers and detectors spot agent prose by its **register**: smoother collocations and tidier sentence structure than the author's own ("settled on", "is determined by" where the author writes "targeted", "depends on"). Word rarity, missing grammar errors and connectors are not the cue. So the author's own sentences carry the piece, and every sentence the agent writes matches the author's register.

Scope of the evidence: up to three spaced fills of about 25 words each, inside about 450 words of the author's text. Longer agent passages were not measured. In earlier tests, agent sentences placed together were flagged as a block.

Evidence: `~/.agents/artifacts/outputs/my-page/2026-11-28/autoresearch-agent-writing/report.md` covers the writer, rules, review and watermark (a blind Fable judge plus Pangram 4.1 over 18 of the author's posts). `~/.agents/artifacts/outputs/my-page/2026-11-28/user-simulator/` covers translation, the edit budget, clustering and connectors.

## Workflow

1. **The author supplies the substance.** Motive, judgments, opinions and the real sequence of events come from the author's own words, gathered by asking (an interview works). When the author thinks in Chinese, they write the English themselves, however rough, and the agent fixes only spelling, grammar, capitalization and shorthand: model translation scored as AI even under personal-writing-style, while the author's own rough English scored human. Order the material by its real sequence ([structure and credibility](#structure-and-credibility)).
   - *Done when:* every judgment and motive in the piece traces to something the author wrote or said.
2. **The agent fills only the gaps.** Facts, numbers and connective explanation the author left out go into marked slots in the author's text, one short fill per slot, with author sentences between fills. Restructuring an author sentence while keeping their phrases is safe; swapping their phrases for clearer ones brings the register back.
   - Writer prompt: the [writer prompt](#writer-prompt), with the contrast pairs from personal-writing-style's Calibration section.
   - Writer call: [writer choice](#writer-choice).
   - *Done when:* each fill states every fact in its notes and nothing else.
3. **Optional review round.** A fresh-context reviewer that knows nothing about the author sees the post with each fill marked and names, per fill, what gives it away and a plainer, correct fix. The writer revises once, and a revision that drops or adds a fact is rejected. On top of step 2 this gained within noise (−0.016, n.s.), so run it only when the author or a check flags a fill. The exact prompts are `REVIEW_PROMPT` and `NO_QUIRKS` in that run's `ar.py`.
   - *Done when:* every flagged fill is revised or kept, with its facts intact.
4. **Fact-check diff.** Check every number, link, command, quote and privacy boundary against its source ([evidence ladder](#evidence-ladder)), and repair only drift, broken links and genuine grammar bugs.
   - *Done when:* every claim matches its source and no polishing pass was added.

## Writer prompt

Paste verbatim: this wording is what was measured. Mark each gap `[SLOT n]` in the post, write terse notes per slot, and format each contrast pair as `Typical AI phrasing: …` / `This writer's phrasing: …`.

```text
Below is a blog post with 3 sentences removed, marked [SLOT 1] to [SLOT 3]. For each slot you get notes on what the missing sentence said. Write the missing text for each slot so it fits the surrounding post: the same voice, the same level of detail, and a natural flow with the sentences before and after it.

Rules:
- One sentence per slot (two only if the notes cannot fit in one).
- Use only what the notes say. Do not add facts, numbers, opinions, causes or examples.
- Write correct, natural English. Do not imitate mistakes or quirks of the surrounding text.
- Match the surrounding writer's level of polish: their typical sentence length, their kind of words and their simple sentence structures. Avoid idioms, flourishes, colons, dashes and transition words the writer does not use. Plain beats elegant. Still do not introduce mistakes.
- The notes were jotted down by someone else, so their wording is not the writer's. Keep every fact, but say it the way the writer would, not with the notes' words.

Examples from other posts by the same writer: the same facts, phrased the typical AI way and the way this writer phrased them. Learn the difference in wording and apply it. Do not take content from them.

<examples>
{contrast pairs}
</examples>

Post:
{post with [SLOT n] markers}

Notes:
{notes per slot}

Output only JSON: {"1": "...", "2": "...", "3": "..."}
```

## Writer choice

Scored by the Fable judge on the dev set, one draw per writer, with the prompt above (AUC, where 0.5 means indistinguishable). Unprompted, Opus, Neon, Carbon and DeepSeek all scored 0.96–0.97. Only the Opus result was re-checked on held-out posts (0.79).

| Writer | AUC | Note |
| --- | --- | --- |
| Claude Fable | 0.75 | best; a neutral Neon judge agreed (0.75) |
| Claude Opus | 0.84 | |
| Gemini 4 Neon | 0.84 | |
| Gemini 4 Carbon | 0.88 | no fact-check flags (the checker is noisy) |
| DeepSeek-flash | 0.95 | barely responds to the rules |

- **Run the writer isolated from global agent instructions.** This was measured on Neon, where loading them raised its AUC from 0.84 to 0.90. The Claude case follows by analogy.
  - Claude: run from `/tmp` with the prompt on stdin: `claude -p --model <model> --effort medium --setting-sources project --system-prompt "You are a careful writing assistant. Follow the user's instructions exactly." --disable-slash-commands --tools "" --no-session-persistence`.
  - agy: `HOME=<scratch> agy --model <gemini-4-neon|gemini-4-carbon> --effort medium --disable-slash-commands -p "<prompt>"`. Here `<scratch>/.gemini/` symlinks every entry of `~/.gemini` except `GEMINI.md` and `AGENTS.md`, and `<scratch>` also links `.config`, `.local` and `.cache`.
  - *Done when:* a probe asking whether the context mentions a phrase unique to the global AGENTS.md answers NO.
- **Watermarks are the author's call.** Anthropic watermarks Claude text, whether the Gemini API does is unconfirmed, and DeepSeek is assumed not to. Rewording fills with another model to clear a watermark brings back that model's register (Opus fills reworded by DeepSeek: 0.84 → 0.995). In one SynthID-Text study at 200 tokens, the mark stayed detectable after 70% synonym swaps and after paraphrase, though with more false positives. Detectability on fills of about 25 words is unknown. Ask the author which matters more when they have not said.

## Measured dead ends

Each one gained little or nothing over the plain writer, or lost:
- the blader/humanizer rule set, which scored worse on both judges in the larger run;
- building fills from the author's own phrases, which dragged in the post's other content;
- voice samples from the author's posts;
- best-of-3 selection;
- a blind detector's reasons as review feedback;
- grammar-fixing the author's text as a way to hide fills;
- connector and filler rules;
- a DeepSeek review loop, whose gains came from dropping and inventing facts.

## Structure and credibility

When ordering the author's material into a piece, replace each tell with its positive target:

- **Template arc** (`Hook → context → comparison → insight → caveat → CTA`): follow the real sequence of what happened, what failed first, and why the next thing was tried.
- **Credibility pre-padding** (`not sponsored`, `real production code` before evidence): earn trust through specifics first; state constraints only when they change interpretation.
- **Slogan closers** (*"Readability does not save a stale answer"*): end on a concrete fact, a next action, or a plain verdict.
- **Engagement-bait endings** (`Curious what others think`): stop at the verdict, or ask one narrow question when a specific answer is needed.
- **Casual veneer on a robotic skeleton:** change the skeleton (real sequence, stakes, constraints) instead of sprinkling slang on top.

## Evidence ladder

Start as high on the ladder as the material allows; a broad claim stands only on lower rungs.

1. **Direct artifact:** code, diff, prompt, command, output, log, screenshot, link
2. **Concrete event:** when, where, what broke, what changed
3. **Observed behavior:** what the tool or person actually did differently
4. **Interpretation:** why that difference mattered
5. **Broad claim:** scoped strictly to rungs 1–4
