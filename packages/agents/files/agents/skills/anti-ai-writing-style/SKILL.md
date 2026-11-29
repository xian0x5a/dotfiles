---
name: anti-ai-writing-style
description: Make agent-written sentences in a published post read as the author's, not AI's. Use when filling gaps in or editing the author's post before publishing, turning their notes or Chinese draft into a post or essay, choosing a prose writer model or pipeline, or reviewing such prose for AI tells. Short replies, comments, and PR or issue bodies need only personal-writing-style.
metadata:
  version: 1.1
  short-description: Polish-matched fills inside the author's own text, with measured writer choice
  audience: Writing and editing
  scope: Who writes which sentences, writer prompt and call, review, fact check, structure
---

# Anti-AI Writing Style

Detectors and blind LLM judges spot agent prose by its **polish level**: smoother collocations and tidier sentence structure than the author's own. For example, the agent writes "settled on" or "is determined by" where the author writes "chose" or "depends on". Word rarity, missing grammar errors and connectors are not the cue. So the author's own sentences carry the piece, and every sentence the agent writes matches the author's polish level.

The evidence covers up to three spaced fills of about 25 words each, inside about 450 words of the author's text. Longer agent passages were not measured, and in earlier tests agent sentences placed together were flagged as a block.

The evidence lives in two folders. `~/.agents/artifacts/outputs/my-page/2026-11-28/autoresearch-agent-writing/report.md` covers the writer, the rules and the review round. `~/.agents/artifacts/outputs/my-page/2026-11-28/user-simulator/` covers translation, the edit budget, clustering and connectors. [reference.md](reference.md) holds the review prompts, the methods that failed, and the watermark evidence.

## Workflow

1. **The author supplies the substance.** Motive, judgments, opinions and the real sequence of events come from the author's own words, gathered by asking; an interview works. When the author thinks in Chinese, they write the English themselves, however rough. The agent fixes only spelling, grammar, capitalization and shorthand, because model translation scored as AI even under personal-writing-style while the author's own rough English scored human. Order the material by its real sequence ([structure and credibility](#structure-and-credibility)).
   - *Done when:* every judgment and motive in the piece traces to something the author wrote or said.
2. **The agent fills only the gaps.** Facts, numbers and connective explanation the author left out go into marked slots in the author's text, one short fill per slot, with author sentences between fills. Editing an author sentence keeps their phrases: restructuring around them is safe, but swapping them for clearer ones raises the polish level. A vague term goes back to the author as a question.
   - Writer prompt: the [writer prompt](#writer-prompt), with the contrast pairs from personal-writing-style's Calibration section.
   - Writer call: [writer choice](#writer-choice).
   - *Done when:* each fill states every fact in its notes and nothing else, author sentences separate the fills, and the writer ran isolated.
3. **Optional review round.** A fresh-context reviewer that knows nothing about the author names what gives each fill away, the writer revises once, and a fact gate rejects any revision that drops or adds a fact. Prompts and results are in [reference.md](reference.md). The measured gain was within noise, so run this round only when the author or a check flags a fill.
   - *Done when:* every flagged fill has a revision that passed the gate, or it keeps its previous fill and the author hears about the flag.
4. **Fact-check diff.** Check every number, link, command, quote and privacy boundary against its source ([evidence ladder](#evidence-ladder)). Repair only drift, broken links and genuine grammar bugs.
   - *Done when:* every claim matches its source and no polishing pass was added.

## Writer prompt

Paste this verbatim, since it is the wording that was measured. Set `3` and the JSON keys to the slot count. Mark each gap `[SLOT n]` in the post and give notes as `[SLOT n]: note; note`. Format each contrast pair as `Typical AI phrasing: …` / `This writer's phrasing: …`.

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
{[SLOT n]: note; note}

Output only JSON: {"1": "...", "2": "...", "3": "..."}
```

## Writer choice

The Fable judge scored each writer on the dev set, one draw per writer, with the prompt above. The score is AUC, where 0.5 means the fills are indistinguishable from the author's sentences. Unprompted, Opus, Neon, Carbon and DeepSeek all scored 0.96–0.97. Only the Opus result was re-checked on held-out posts, where it scored 0.79.

| Writer | AUC | Note |
| --- | --- | --- |
| Claude Fable | 0.75 | best; a neutral Neon judge agreed (0.75) |
| Claude Opus | 0.84 | |
| Gemini 4 Neon | 0.84 | |
| Gemini 4 Carbon | 0.88 | no fidelity flags (the checker is noisy) |
| DeepSeek-flash | 0.95 | barely responds to the rules |

- **Run the writer isolated from global and project agent instructions.** This was measured on Neon, where loading them raised AUC from 0.84 to 0.90. The Claude case follows by analogy.
  - Claude: run from `/tmp` with the prompt on stdin: `claude -p --model <fable|opus> --effort medium --setting-sources project --system-prompt "You are a careful writing assistant. Follow the user's instructions exactly." --disable-slash-commands --tools "" --no-session-persistence`.
  - agy: run from an empty directory: `HOME=<scratch> agy --model <gemini-4-neon|gemini-4-carbon> --effort medium --disable-slash-commands -p "<prompt>"`.
    - `<scratch>/.gemini/` symlinks every entry of `~/.gemini` except `GEMINI.md` and `AGENTS.md`.
    - `<scratch>` also links `.config`, `.local` and `.cache`.
  - *Done when, once per setup:* a probe asking whether the context mentions a phrase unique to the global AGENTS.md answers NO.
- **Watermarks are the author's call.** Claude text carries a watermark, a Gemini watermark is unconfirmed, and DeepSeek is assumed to have none. Rewording the fills with another model to clear a mark brings back that model's polish level. Details are in [reference.md](reference.md). Ask the author which matters more when they have not said.

## Structure and credibility

When ordering the author's material into a piece, aim for each target in place of its tell:

- **Follow the real sequence** of what happened, what failed first, and why the next thing was tried. It replaces the template arc `Hook → context → comparison → insight → caveat → CTA`.
- **Earn trust through specifics first,** and state a constraint only when it changes the interpretation. It replaces pre-padding such as `not sponsored` or `real production code` placed before the evidence.
- **End on a concrete fact, a next action, or a plain verdict.** It replaces slogan closers (*"Readability does not save a stale answer"*).
- **Stop at the verdict,** or ask one narrow question when a specific answer is needed. It replaces engagement bait (`Curious what others think`).
- **Change the skeleton** (real sequence, stakes, constraints) rather than sprinkling slang on top of a robotic one.

## Evidence ladder

Start as high on the ladder as the material allows; a broad claim stands only on lower rungs.

1. **Direct artifact:** code, diff, prompt, command, output, log, screenshot, link
2. **Concrete event:** when, where, what broke, what changed
3. **Observed behavior:** what the tool or person actually did differently
4. **Interpretation:** why that difference mattered
5. **Broad claim:** scoped strictly to rungs 1–4
