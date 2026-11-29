# anti-ai-writing-style: reference

Detail behind [SKILL.md](SKILL.md): the review-round prompts, the methods that failed, and the watermark evidence.

## Review-round prompts

All three are verbatim from the measured harness. Change `3` and the slot list to match the slot count.

Reviewer, a fresh context that knows nothing about the author. It gets the post with each fill wrapped in `⟦Sn⟧ … ⟦/Sn⟧`:

```text
Below is a blog post. The passages marked ⟦S1⟧ … ⟦/S1⟧, ⟦S2⟧ … ⟦/S2⟧ and ⟦S3⟧ … ⟦/S3⟧ were written later by someone else to fill gaps. A good fill reads as if the original writer had written it.

For each marked passage, say whether it blends in. If it does not, name concretely what gives it away compared with the surrounding text (word choice, sentence structure, rhythm, tone, level of detail, how it connects to its neighbours) and how to fix it, in at most 3 short points. Never suggest adding new information.
Never suggest introducing mistakes, dropped words, odd grammar or other quirks, even if the surrounding text has them; suggest only plainer, correct alternatives.

Output only JSON: {"1": {"blends_in": true, "issues": []}, "2": ..., "3": ...}

{post with marked fills}
```

Without the "Never suggest introducing mistakes" line, the reviewer told the writer to copy the author's non-native habits.

Writer revision. It uses the same rules and contrast pairs as the writer prompt:

```text
Below is a blog post with 3 sentences removed, marked [SLOT 1] to [SLOT 3], the notes for each slot, your previous fills, and a reviewer's comments on them. Rewrite each fill so it addresses the comments and fits the surrounding post.

{rules}
{contrast pairs}
Post:
{post with [SLOT n] markers}

Notes:
{notes per slot}

Previous fills:
{[SLOT n]: previous fill}

Reviewer comments:
{reviewer JSON}

Output only JSON: {"1": "...", "2": "...", "3": "..."}
```

Fact gate. A slot answered `false` keeps its previous fill:

```text
Each slot has notes and a new fill. Answer whether the fill states every fact in the notes and adds no fact, place, name, number, cause or example that the notes do not contain. Rewording is fine.

{[SLOT n] / Notes: … / Fill: … for each slot}

Output only JSON: {"1": true, "2": false, "3": true}
```

What was measured:
- Two review rounds on top of the polish rule alone, without the gate, moved AUC from 0.891 to 0.875, within noise.
- Review on top of the full writer prompt with contrast pairs was not tested.
- With a DeepSeek writer, the loop's apparent gain came from dropping and inventing facts. The gate removed both the violations and the gain.

## Measured dead ends

Each one gained little or nothing over the plain writer, or lost:
- The blader/humanizer rule set scored worse on both judges.
- Building fills from the author's own phrases dragged in the post's other content: 9 fidelity violations, against 4 for the baseline.
- Voice samples from the author's posts, best-of-3 selection, and a blind detector's reasons used as review feedback all stayed within noise.
- Grammar-fixing the author's text to hide the fills barely moved the fills, and it raised the judge's AI scores on the author's own sentences.
- Connector and filler rules backfired on held-out text: 6 of 15 insertions flagged, against 1 of 15 without them.
- With DeepSeek as the writer, every prompt, selection and input change stayed at 0.92–0.97, and the one loop that went lower did so by breaking facts.

## Watermarks

- **Claude:** Anthropic announced in August 2026 a watermark based on SynthID-Text, starting with new models and retrofitting older ones.
- **Gemini API:** whether it watermarks text is unconfirmed. A Google developer forum thread answers both ways.
- **DeepSeek:** assumed to carry no watermark.
- **Rewording to remove a watermark:** another model rewording the fills brings back that model's polish level. With Opus fills reworded by DeepSeek:

  | Reword | 4-grams kept | AUC |
  |---|---|---|
  | Light | 37% | 0.915 |
  | Strong | 8% | 0.995, about a baseline |

  The same prompt without rewording scored 0.84.
- **Does the mark survive?** In one SynthID-Text robustness study (arXiv 2508.20228: 200 tokens, a 1.3B model), the mark stayed detectable after 70% synonym substitution (TPR 0.82) and after a paraphrase attack (TPR 0.895, FPR 0.23).
- **Short fills:** detectability on fills of about 25 words is unknown.
