# Subagent routing

Heuristic reference for routing each subagent by role to a `(model, effort)` pair via capability rungs, plus budget and scope rules. The parent may pick a higher rung when the task needs it.

| Role                                                                                           | Rung     |
| ---------------------------------------------------------------------------------------------- | -------- |
| Mechanical search, extraction, reformatting                                                    | small    |
| Implementation or tests: instructions/plan cover it, or gaps are routine                       | standard |
| Implementation where gaps need expertise and errors may pass tests                             | frontier |
| Code review (default pre-ship audit: routine code, docs, configs, test-covered changes)        | frontier |
| Debugging without a lead                                                                       | apex     |
| New approach needed: novel mechanism/research design, or known approaches stalled              | peak     |
| Final review (high-stakes: architecture, security, irreversible data/migrations, global rules) | peak     |
| Advisor: second opinion on a decision                                                          | peak     |

- Default pre-ship audits to `Code review` (`frontier`), raising to the implementation's rung whenever higher (using `Final review` at `peak`): implementer mistakes get caught downstream, a reviewer's miss ships silently. Reserve `Final review` (`peak`) otherwise for high-stakes changes where a subtle, unguarded miss is costly (architecture/protocol contracts, security/permissions, irreversible data/migrations, or global agent/methodology rules).
- New approach needed: when unstalling, pick a provider family other than the one that stalled, if one meets the rung; more effort from the same model searches the same ground.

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
  - *More thought*: resolve the column right of the current cell within the same provider (steps 1–3); if none qualifies, resolve that column across all providers (steps 1–5, keeping step 2 hard constraints enforced), or treat as *Peak exhausted* if no qualifying cell exists.
  - *Missing knowledge or skill*: among rows above the current one that have a cell at or right of the current cell's column, resolve candidates using steps 1–5 above (step 2 hard constraints evaluate against all harness-available families, not just rows above—never escalate a hard-constrained subagent into `Claude`; spawn a separate factual-reference subagent if only an isolated lookup is needed) and take the chosen row's leftmost qualifying cell; if no candidate exists, treat as *Peak exhausted*.
  - *Peak exhausted*: when `peak` fails (or a hard constraint leaves no qualifying `peak` cell), switch to `New approach needed`; when every qualifying `peak` family has failed (or none remains), escalate to the user.
- **Missing effort level**: if the harness lacks a cell's effort level, use the next higher level it offers; if none is higher, pick another row in that column.

Matrix cells calibrated to AA Intelligence Index v5.1 (2026-12-21) for convergent cost/effort tiering (Track B cross-check against Epoch AI and ARC-AGI-3 Standard pending next benchmark run; recalibrations follow `~/.agents/docs/subagent-routing-calibration.md`). Empty cells omit effort levels that miss a rung's bar or are dominated within the same model. Hands-on behavioral evidence overrides all benchmarks.

### Role exceptions

- **ML, statistics, recursive self-improvement (RSI), GPU/accelerator compute-kernel optimization, or research-level math/TCS/cryptanalysis** (training, model design, experiments, statistical models, agent loops that propose, ship, and measure their own improvements; GPU/ML-accelerator compute-kernel optimization; research in cryptography, number theory, complexity theory, quantum algorithms, algebraic geometry, and combinatorics — not routine TLS/hashing or ordinary driver/graphics code), in any role including review: hard constraint overriding the rankings below — exclude the `Claude` family whenever another available family meets the rung or already covers `apex` (so stepping up to an empty non-`Claude` `peak` cell treats as *Peak exhausted* rather than leaking to `Claude`); use `Claude` only when no other available family reaches the rung (or `apex`), then get a non-Anthropic review when another family is available. (Anthropic limits Claude 5.x capabilities or blocks requests in LLM pretraining, accelerator kernels, and research-level math/cryptanalysis, and Opus 5.6 shows prompt-sensitive GPU-kernel slowdowns.)
- **Open-ended or innovation-driven research, methodology, selection/evaluation rules, and novel mechanism design** (research workflows, hypothesis/mechanism exploration, feature/signal/gating/scoring rules, and agent rules or skills governing research/novelty), in any role including review and `Advisor`: hard constraint overriding the rankings below — exclude the `Claude` family whenever another available family meets the rung or already covers `apex` (so stepping up to an empty non-`Claude` `peak` cell or retrying *Missing knowledge or skill* treats as *Peak exhausted* rather than leaking to `Claude`; when only `Claude` qualifies, warn and escalate to the user rather than letting `Claude` silently author or gate methodology/selection rules). Carve-out: in innovative projects, `Claude` may still run subagents whose brief is explicitly scoped to targeted error-checking (concrete bugs, data leakage, contract violations) or factual reference, with methodology, scoring/gating criteria, and kill/stop decisions kept out of scope. (Hands-on evidence: Claude systematically introduces null bias, stacked rejection gates, myopic linear filtering, and Type II error traps.)
- **Final review and advisor**: both start at `peak` because misses ship silently; keep advisor exchanges short (a question in, an answer back). `Gemini Carbon (high)` counts as `peak` for these two roles. Rank available `peak` picks (after applying the hard constraints above): (1) a different family than the parent, preferring `Gemini Carbon (high)`, then `Claude Fable 5.2 (max)`, then `Claude Opus 5.6 (xhigh)` (until hands-on results clear Opus 5.6's undisclosed overcaution and lower Coding Agent repo Q&A), ahead of `GPT Astra (max)` (until hands-on results clear Astra's higher Omniscience hallucination and weaker Coding Agent repo Q&A); (2) the parent family's `peak` pick in the same preference order when no other qualifying family is available.
- **New approach needed**: `Gemini Neon (xhigh)` counts as `peak`; it overclaims, so verify its results independently. Exclude the `Claude` family whenever another qualifying `peak` family is available (when unstalling, another non-stalled `peak` family, unless an ML or research/innovation hard constraint above also excludes `Claude`).

## Budget and scope

- Set subagent timeouts or budgets only when requested or required; keep them generous.
- Give concurrent subagents non-overlapping scopes: overlap duplicates context and work.

## Staleness

This doc is stale when you judge a pick in it a poor fit for a case, such as one that took repeated retries; when a provider already in the matrix offers a better pick, shifts pricing enough to change value order, moves between subscribed and pay-as-you-go, or ships a new version of a listed model; or when the matrix names a retired model. Then suggest an update to the user (naming the role, the pick that failed, and the pick that worked) and follow `~/.agents/docs/subagent-routing-calibration.md` when updating.
