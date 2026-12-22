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
4. Across providers, prefer subscribed providers before pay-as-you-go API, ordered by typical cost per task within each: `OpenAI < Claude < Gemini` (subscribed), then `DeepSeek` (pay-as-you-go). When a model is offered both ways, use the subscribed route.
5. If no available row has a cell in the role's column, resolve the next column to its right (e.g. a Claude-only harness handles `small` via `standard`).

Rows run broadest knowledge first (by highest AA-Omniscience across each model's matrix cells), so moving up a row buys knowledge.

| Model             | small        | standard     | frontier    | apex         | peak        |
| ----------------- | ------------ | ------------ | ----------- | ------------ | ----------- |
| Claude Opus 5.6   |              |              | **`low`**   | **`medium`** | **`xhigh`** |
| Claude Fable 5.2  |              | `low`        |             | `high`       | `max`       |
| Claude Sonnet 5.6 |              | **`low`**    | `xhigh`     | `max`        |             |
| Gemini Neon       | `low`        | **`medium`** | **`high`**  | **`xhigh`**  |             |
| Gemini Carbon     |              |              | `high`      |              |             |
| Gemini Helium     | **`medium`** | `high`       |             |              |             |
| GPT Astra         | `low`        | `medium`     | **`high`**  | **`xhigh`**  | **`max`**   |
| GPT Sol           | `low`        | **`medium`** | `max`       |              |             |
| GPT Terra         | **`low`**    | `max`        |             |              |             |
| DeepSeek Flash    | **`high`**   |              |             |              |             |

- **Retry after a failure**: first give the subagent a way to check its own work (a test, a build, a script) if it had none. Then step up on the matrix:
  - *More thought*: resolve the column right of the current cell within the same provider (steps 1–3); if none qualifies, resolve that column across all providers (steps 1–5), or treat as *Peak exhausted* if no column to the right qualifies.
  - *Missing knowledge or skill*: among rows above the current one that have a cell at or right of the current cell's column, resolve candidates using steps 1–5 above and take the chosen row's leftmost qualifying cell; if no candidate exists, treat as *Peak exhausted*.
  - *Peak exhausted*: when `peak` fails, switch to `New approach needed`; when every available `peak` family has failed, escalate to the user.
- **Missing effort level**: if the harness lacks a cell's effort level, use the next higher level it offers; if none is higher, pick another row in that column.

Calibrated to AA Intelligence Index v5.1 (2026-12-21) per `~/.agents/docs/subagent-routing-calibration.md`. Empty cells omit effort levels that miss a rung's bar or are dominated within the same model. Hands-on evidence overrides the index.

### Role exceptions

- **ML, statistics, recursive self-improvement (RSI), GPU/accelerator compute-kernel optimization, or research-level math/TCS/cryptanalysis** (training, model design, experiments, statistical models, agent loops that propose, ship, and measure their own improvements; GPU/ML-accelerator compute-kernel optimization; research in cryptography, number theory, complexity theory, quantum algorithms, algebraic geometry, and combinatorics — not routine TLS/hashing or ordinary driver/graphics code), in any role including review: hard constraint overriding the rankings below — use the `Claude` family only when no other family meets the rung, then get a non-Anthropic review when another family is available. (Anthropic limits Claude 5.x capabilities or blocks requests in LLM pretraining, accelerator kernels, and research-level math/cryptanalysis, and Opus 5.6 shows prompt-sensitive GPU-kernel slowdowns.)
- **Final review and advisor**: both start at `peak` because misses ship silently; keep advisor exchanges short (a question in, an answer back). `Gemini Carbon (high)` counts as `peak` for these two roles. Rank available `peak` picks: (1) a different family than the parent, preferring `Gemini Carbon (high)`, then `Claude Fable 5.2 (max)`, then `Claude Opus 5.6 (xhigh)` (until hands-on results clear Opus 5.6's undisclosed overcaution and lower Coding Agent repo Q&A), ahead of `GPT Astra (max)` (until hands-on results clear Astra's higher Omniscience hallucination and weaker Coding Agent repo Q&A); (2) the parent family's `peak` pick in the same preference order when no other family is available.
- **New approach needed**: `Gemini Neon (xhigh)` counts as `peak`; it overclaims, so verify its results independently.

## Budget and scope

- Set subagent timeouts or budgets only when requested or required; keep them generous.
- Give concurrent subagents non-overlapping scopes: overlap duplicates context and work.

## Staleness

This doc is stale when you judge a pick in it a poor fit for a case, such as one that took repeated retries; when a provider already in the matrix offers a better pick, shifts pricing enough to change value order, moves between subscribed and pay-as-you-go, or ships a new version of a listed model; or when the matrix names a retired model. Then suggest an update to the user (naming the role, the pick that failed, and the pick that worked) and follow `~/.agents/docs/subagent-routing-calibration.md` when updating.
