# Subagent routing calibration

Procedure for updating `subagent-routing.md` when any trigger in its `Staleness` section fires. Edit source files in the `main` dotman repo (`packages/agents/files/agents/docs/`; find its path from any workspace via `dotman --no-confirm --json info tracked main:agents`), then sync live to `~/.agents/docs/`.

- **Hands-on-only updates** (no fresh benchmark data): for `Role exceptions` edits, update the exception, record the concrete role/failure/win in the baseline artifact and commit message, and run Step 4; when lifting an active safety margin, skip the benchmark fetch in Step 1, rerun Steps 2–3 on the baseline artifact's numbers, and run Step 4.

## 1. Collect primary benchmark data (dual-track)

Read primary benchmark pages or APIs directly rather than web-search summaries (search summaries fabricate per-effort numbers and mix harnesses).

- Read the latest `~/.agents/artifacts/outputs/dotfiles/*/subagent-routing-matrix-calibration/calibration-evidence.md` as the baseline for active margins, hands-on status, omission reasons, and provider billing status (subscribed vs. pay-as-you-go; confirm any billing change with the user).
- **Track A — Convergent engineering & cost/effort ruler (Artificial Analysis):** pull per-effort data for every listed model, new candidate, and same-provider sibling from `https://artificialanalysis.ai/models/<slug>`, plus real-harness data from `https://artificialanalysis.ai/agents/coding-agents`. Use an official AA API if one exposes per-effort and Coding Agent Index metrics; otherwise read the pages directly (falling back to the `browser` skill if HTTP fetch omits the scores). Record the AA Intelligence Index version and capture date. Capture per `(model, effort)`: `II` (Intelligence Index), `Coding` = mean(`FrontierCode 2.0` [`FC2.0`], `Terminal-Bench 4.1` [`TB4.1`]), `Omniscience` and hallucination rate, single-task API cost (`$/task`), and latency (`time`). From Coding Agent Index, capture overall score, `FC2.0`, `SWE-Atlas-QnA`, `Terminal-Bench v4` (`TB4`), `$/task`, and safety fallback/refusal rate.
- **Track B — Independent frontier, research & innovation cross-check (Epoch AI + ARC-AGI-3):** for every `frontier`/`apex`/`peak` candidate and research/innovation contender, collect primary scores from:
  - **Epoch AI Benchmarking Hub** (`https://epoch.ai/benchmarks`): `ECI` (Epoch Capabilities Index), `WeirdML v3` (agentic ML engineering on unfamiliar datasets), `FrontierMath` (Tier 4 / Open Problems / Erdős), and `ForecastBench` (zero-contamination real-world forecasting under uncertainty).
  - **ARC-AGI-3** (`https://arcprize.org/leaderboard`): **Standard Harness** scores (fluid novel-rule exploration; ignore near-saturated Provider Adapter scores).
  - Optional qualitative check when published for the model: `LiveIdeaBench` / `NoveltyBench` (divergent ideation / mode collapse) and `METR` time horizons.
  - Because Track B benchmarks may lag brand-new releases, mark unavailable models `pending` in the artifact rather than blocking or inventing scores, and defer research/innovation `peak` clearance until Track B or hands-on evidence lands (Track A's per-effort `New-model safety margin` remains governed independently by Step 2).

## 2. Place matrix cells

Use Track A (AA) as the mechanical per-effort placer for convergent engineering (`small`–`peak`), since only AA reports uniform per-effort `$/task` and latency. Assign each reasoning `(model, effort)` point (excluding non-reasoning variants) to the **highest rung** whose bar it clears, then put the **lowest effort** assigned to each rung in that cell. Leave a rung empty when no effort maps to it.

| Rung     | II bar | Coding bar |
| -------- | ------ | ---------- |
| small    | ≥ 24   | ≥ 19       |
| standard | ≥ 45   | ≥ 45       |
| frontier | ≥ 53   | ≥ 51       |
| apex     | ≥ 57.5 | ≥ 54       |
| peak     | ≥ 60.5 | ≥ 55       |

- **AA index rescaling**: if a new AA index version rescales scores so stable reference picks shift rungs, adjust the five bars so each reference pick lands in its original rung (`Haiku 5.5 high` / `GPT Terra low` in `small`, `Neon medium` / `GPT Sol medium` in `standard`, `Neon high` / `Opus 5.5 xhigh` in `frontier`, `Fable 5.2 high` / `Neon xhigh` in `apex`, `Fable 5.2 max` in `peak`).
- **Omit near-equal-cost lower rungs**: leave a cell empty when its `$/task` is ≥ 80% of a higher rung's cell on the same model (e.g. `Gemini Carbon` below `high`), except when omitting it would leave the cheapest remaining same-provider sibling in that column at a higher `$/task` than the higher rung's cell.
- **New-model safety margin**: for a model with no hands-on record in the baseline artifact's `Active margins and hands-on status` section, when a raw `frontier`–`peak` pick clears its bar by < 1.5 II (raise that cell) or its Coding Agent Index rank trails its Intelligence Index rank by ≥ 3 places (raise all `frontier`–`peak` cells), step each raised cell up by one effort level when a higher effort with a published II exists (placing a displaced effort in the rung below if that rung is empty). Record the model's status, raw picks, triggers, and exit condition in the artifact; remove the margin once hands-on runs clear the model without repeated retries or the Coding Agent Index rank gap closes below 3. Flag high Omniscience hallucination (> 55%), lagging `SWE-Atlas-QnA`, high safety fallback/refusal rate, or undisclosed overcaution in `Role exceptions` for final review and advisor.
- **Track B cross-check & behavioral veto**: clearing AA's Matrix `peak` bar does not clear a model for `New approach needed` or research/innovation `peak` roles on AA `II` alone—cross-check against Track B (`Epoch AI`, `ARC-AGI-3 Standard`) and record any AA-vs-Track-B divergence in the artifact and `Role exceptions`. Whenever a non-excluded `peak` candidate has Track B `pending` or diverging downward from AA `II`, explicitly gate or down-rank it in `Role exceptions` (and place any new `peak` model explicitly in `Final review and advisor`'s named order) so Matrix `peak` resolution cannot silently route research/innovation `peak` work to it. Automated benchmarks (both Track A and Track B) evaluate fixed objectives and cannot catch behavioral conservatism (null bias, stacked rejection gates, linear gatekeeping, undisclosed overcaution); hands-on behavioral evidence vetoes a model for research/innovation roles regardless of headline benchmark scores.
- **Retire dominated models**: drop a model row when a same-provider sibling, at the same or lower effort, beats it on `II`, `Coding`, and latency at every effort that clears a rung bar while costing less per task, or at most 10% more at the same per-token list price, and every active harness that offers the dropped model also offers another row with a cell in or right of each column the dropped row filled (same-provider on single-provider harnesses). Never drop a row named in `Role exceptions`.

## 3. Bold winners, row order, and exceptions

- **Bold**: mark at most one **bold** cell per provider in each column.
  - In `small`: pick the lowest `$/task` cell in that provider (breaking equal-cost ties by lower latency, then higher `II`).
  - In `standard`–`peak`: drop strictly dominated siblings, start from the lowest `$/task` cell (breaking equal-cost ties by lower latency, then higher `II`), and upgrade to a higher-scoring sibling when it gains ≥ 3 II while either staying within 10% of `$/task` or cutting latency by > 2× at ≤ 2.5× `$/task`. Keep qualifying non-bold cells plain for harnesses lacking the bold sibling.
- **Row order**: sort rows top-to-bottom by highest `Omniscience` among each model's matrix-included cells (preserving each provider's internal size order on ties ≤ 1 pt when neither model dominates the other).
- **Provider cost order**: rank subscribed providers ahead of pay-as-you-go API providers; within each group, compare `$/task` of the bold cells across shared columns at each provider's week-averaged rate (accounting for off-peak discounts when AA evaluates at peak list prices, and breaking mixed-column ties by lower-rung/high-volume cost or subscription quota headroom) and update the cross-provider cost order in `subagent-routing.md` if it flips.
- **Role exceptions**: hands-on behavioral warnings, vetoes, and promotions override both AA and Track B scores until new hands-on evidence supersedes them; Track B scores (`Epoch AI`, `ARC-AGI-3 Standard`) inform `peak` / `New approach needed` promotions when AA `II` under-represents open-ended reasoning.

## 4. Archive, review, and deploy

Complete all four steps before closing:

1. Save the Track A per-effort table, Coding Agent Index table (including fallback/refusal rates), Track B cross-check table (`Epoch AI` + `ARC-AGI-3 Standard`, with `pending` noted where lagging), provider billing status, `Active margins and hands-on status` section, and omission/bold/behavioral rationale to `~/.agents/artifacts/outputs/dotfiles/<YYYY-MM-DD>/subagent-routing-matrix-calibration/calibration-evidence.md` (for hands-on-only updates, append to or carry forward the baseline artifact's benchmark tables without bumping capture dates).
2. Update `packages/agents/files/agents/docs/subagent-routing.md` (benchmark versions/dates, matrix, cost order, and `Role exceptions` as changed). Search callers (`rg "subagent-routing" packages/agents/files/agents/`) to catch term or assumption drift.
3. Run an independent review routed via `subagent-routing.md`'s own role table (`Final review of high-stakes changes` for structural or rule edits; `Code review` for single-row model updates; preferring another qualifying family when available), auditing the diff and artifact against placement/margin, Track B/behavioral-veto, `Role exceptions`, resolution, retry, and missing-effort rules.
4. Preview with `dotman --no-confirm sync main:agents.d_agents --dry-run`, then run `dotman --no-confirm sync main:agents.d_agents` (use `dotman --no-confirm push main:agents.d_agents` after `--dry-run` when adding a new file with no Sync Base). Verify live parity with `diff -q` on each edited file against `~/.agents/`, and commit in the `main` dotfiles repo.
