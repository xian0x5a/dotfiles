# Subagent routing

Heuristic reference for routing each subagent by role to a model tier and effort, and for its budget and scope rules. The parent may pick a higher tier for a listed role when the task needs it.

| Role                                                                     | Tier     | Effort        |
| ------------------------------------------------------------------------ | -------- | ------------- |
| Mechanical search, extraction, reformatting                              | small    | `low`         |
| Implementation or tests: instructions/plan cover it, or gaps are routine | standard | `medium`      |
| Implementation where gaps need expertise and errors may pass tests       | frontier | `high`        |
| Code review                                                              | frontier | `high`        |
| Debugging without a lead                                                 | apex     | `high`        |
| New approach needed: known approaches have stalled                       | apex     | `xhigh`       |
| Final review of high-stakes changes                                      | apex     | `xhigh`       |
| Advisor: second opinion on a decision                                    | apex     | `xhigh`       |

- Give review a tier at or above the implementation it checks: implementer mistakes get caught downstream, a reviewer's miss ships silently.
- Advisor and final review buy an independent read: prefer a model that differs from the parent's. Both start at `xhigh`: their misses ship silently, so no failure triggers the retry below. Keep an advisor exchange short: a question in, an answer back.
- New approach needed: pick a family other than the one that stalled, if one meets the tier; more effort from the same model searches the same ground.
- Running a smaller tier than listed: only a `⁺` model, with effort raised one level.
- Retry after a failure: first give the subagent a way to check its own work (a test, a build, a script) if it had none. Then one step up: raise effort while below `high`, otherwise move up a tier and drop effort one level. Effort buys more thought, a tier buys knowledge and skill: when the failure shows the model lacked those, move up a tier directly. Effort above `high` is the last resort, once apex at `high` has failed.
- Families without a level (e.g. no `max`): use the nearest; on a tie, round up.

## Budget and scope

- Set subagent timeouts or budgets only when requested or required; keep them generous.
- Give concurrent subagents non-overlapping scopes: overlap duplicates context and work.

## Tiers

At delegation time, resolve a tier to a model the harness reports as available.

| Tier       | Examples                         |
| ---------- | -------------------------------- |
| apex       | Fable                            |
| frontier   | Opus, Gemini Carbon, Gemini Neon |
| standard   | Sonnet, Gemini Hydrogen          |
| small      | Haiku, GPT Luna, DeepSeek Flash⁺ |

`⁺` marks a model that can stand in for the tier above when effort is raised one level.

Apex models are the strongest at carrying out the hardest work and cost more per token than frontier. Reach for apex where frontier would need effort above `high`: past `high`, one more effort level costs about as much as the next tier and buys less.

### Role exceptions

- Gemini Carbon counts as apex for final review and advisor.
- Gemini Neon counts as apex when a new approach is needed; it overclaims, so verify its results independently.
- Claude family on ML, statistics, or recursive self-improvement (RSI) work (training, model design, experiments, statistical models, agent loops that propose, ship, and measure their own improvements), in any role including review: use only when no other family meets the tier, then get a non-Anthropic review.

## Staleness

This doc is stale when you judge a pick in it a poor fit for a case, such as one that took repeated retries; when a provider (subscription) already in the tier list offers a better pick than the one listed, such as Gemini 4 over Gemini 3; or when the list names a retired model. Then suggest an update to the user, naming the role, the pick that failed, and the pick that worked.
