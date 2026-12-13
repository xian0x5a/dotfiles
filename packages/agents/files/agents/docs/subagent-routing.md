# Subagent routing

Heuristic reference for routing each subagent by role to a `(model, effort)` pair via capability rungs, plus budget and scope rules. The parent may pick a higher rung when the task needs it.

| Role                                                                     | Rung     |
| ------------------------------------------------------------------------ | -------- |
| Mechanical search, extraction, reformatting                              | small    |
| Implementation or tests: instructions/plan cover it, or gaps are routine | standard |
| Implementation where gaps need expertise and errors may pass tests       | frontier |
| Code review                                                              | frontier |
| Debugging without a lead                                                 | apex     |
| New approach needed: known approaches have stalled                       | peak     |
| Final review of high-stakes changes                                      | peak     |
| Advisor: second opinion on a decision                                    | peak     |

- Give review a rung at or above the implementation it checks: implementer mistakes get caught downstream, a reviewer's miss ships silently.
- New approach needed: pick a provider family other than the one that stalled, if one meets the rung; more effort from the same model searches the same ground.

## Matrix

Resolve the role's rung column to an available `(model, effort)` cell in this order:

1. Keep only models the harness reports as available.
2. Apply hard constraints and role exceptions below.
3. Within each provider, take its **bold** cell (best value in that provider for the column); if unavailable, take that provider's highest-row available plain cell.
4. Across providers, prefer lower typical cost per task (`OpenAI < DeepSeek < Gemini < Claude`).

Rows run broadest knowledge first (by AA-Omniscience across matrix cells), so moving up a row buys knowledge.

| Model           | small        | standard     | frontier    | apex        | peak      |
| --------------- | ------------ | ------------ | ----------- | ----------- | --------- |
| Claude Fable    |              | **`low`**    |             | **`high`**  | **`max`** |
| Gemini Neon     | `low`        | **`medium`** | **`high`**  | **`xhigh`** |           |
| Gemini Carbon   |              |              | `high`      |             |           |
| Claude Opus     | `low`        | `high`       | **`xhigh`** |             |           |
| Gemini Hydrogen | **`medium`** | `high`       |             |             |           |
| GPT Astra       | `low`        | `medium`     | **`high`**  | **`xhigh`** | **`max`** |
| GPT Sol         | `low`        | **`medium`** | `max`       |             |           |
| GPT Terra       | **`low`**    | `max`        |             |             |           |
| Claude Sonnet   | `medium`     | `xhigh`      |             |             |           |
| Claude Haiku    | **`high`**   |              |             |             |           |
| DeepSeek Flash  | **`high`**   |              |             |             |           |

- **Retry after a failure**: first give the subagent a way to check its own work (a test, a build, a script) if it had none. Then step up on the matrix:
  - *More thought*: move right to the next cell in the same row; if the row has no cell further right, resolve the next column using steps 1–4 above.
  - *Missing knowledge or skill*: among rows above the current one that have a cell at or right of the current column, resolve candidates using steps 1–4 above and take the chosen row's leftmost qualifying cell.
  - *Peak exhausted*: when `peak` fails, switch to `New approach needed`; when every available `peak` family has failed, escalate to the user.
- **Missing effort level**: if the harness lacks a cell's effort level, use the next higher level it offers; if none is higher, pick another row in that column.

Calibrated to AA Intelligence Index v5.0.2 (2026-12-13): `small` ≥25, `standard` ≥48 (Coding ≥45), `frontier` ≥56 (Coding ≥51), `apex` ≥61 (Coding ≥54), `peak` ≥63.5 (Coding ≥55). GPT Astra `frontier` and `apex` sit one effort above raw score as margin for a new model. Empty cells omit points that miss a threshold or are dominated within the same model (such as Fable `medium` missing Coding ≥51 for `frontier`, Fable `xhigh` adding negligible gain over `high`, Astra `persistent`, Carbon below `high`, and small models at `low` where agentic scores collapse). Hands-on evidence overrides the index.

### Role exceptions

- **ML, statistics, or recursive self-improvement (RSI)** (training, model design, experiments, statistical models, agent loops that propose, ship, and measure their own improvements), in any role including review: hard constraint overriding the rankings below — use the `Claude` family only when no other family meets the rung, then get a non-Anthropic review.
- **Final review and advisor**: both start at `peak` because misses ship silently; keep advisor exchanges short (a question in, an answer back). `Gemini Carbon (high)` counts as `peak` for these two roles. Rank available `peak` picks: (1) a different family than the parent, preferring `Gemini Carbon (high)` and `Claude Fable (max)` ahead of `GPT Astra (max)` (until hands-on results clear Astra's higher Omniscience hallucination and weaker Coding Agent repo Q&A) and breaking ties by step 4; (2) the parent family's `peak` pick when no other family is available.
- **New approach needed**: `Gemini Neon (xhigh)` counts as `peak`; it overclaims, so verify its results independently.

## Budget and scope

- Set subagent timeouts or budgets only when requested or required; keep them generous.
- Give concurrent subagents non-overlapping scopes: overlap duplicates context and work.

## Staleness

This doc is stale when you judge a pick in it a poor fit for a case, such as one that took repeated retries; when a provider (subscription) already in the matrix offers a better pick or ships a new version of a listed model; or when the matrix names a retired model. Then suggest an update to the user, naming the role, the pick that failed, and the pick that worked.
