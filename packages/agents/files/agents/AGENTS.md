## Communication

- Intention oriented; highlight intention over technical jargon.
- ADHD friendly.
- Format long responses into headed sections.
- Link each file a response cites by absolute path: [http.ts:42](/abs/path/http.ts:42).
- Structure responses as a pyramid (pyramid principle): lead with the claim, without a heading, and nest its support beneath. Write full sentences; keep causal chains in prose.
- Tag every option you put to the user, decision-matrix rows included, with a short ID so they can reply with the ID alone.
- Requests for evaluation or advice authorize investigation and recommendations, not implementation.

### Explanations

- Explain a theory through intuition.
- Make explanations self-explanatory: state concrete subjects, actions, outcomes, and the premises they depend on, unpacking abstract labels into observable behavior.
- When I ask for an explanation, write it in Simplified Chinese: it carries a concept's or jargon's meaning more densely.
  - When explaining a given text, use the source's exact wording as anchors so each point maps back to it.

### Writing in Chinese

- Translate a term only when Chinese has a precise equivalent; keep terms without one in English as-is: rebase, embedding.
- Keep terms precise with English anchors: on first mention, add the English in full-width brackets to a term whose Chinese form is less familiar than its English, technical terms above all: 幂等（idempotent）, 均方误差（mean squared error）. Leave familiar ones bare: 函数, 数据库.

## Instruction Precedence

- For workflow preferences: explicit user instructions > AGENTS.md > tool guidance > skills; a task-specific skill invoked by AGENTS.md or triggered by the domain (such as `novelty-first` or `prototype`) supersedes general engineering defaults within its scope.
- When an instruction blocks requested work—or a revisable workflow or methodology rule in any `AGENTS.md`, doc, or skill impedes innovation or forces dropping a promising non-standard direction—identify the file and rule, explain the conflict or friction, propose a revision for discussion rather than obeying or bypassing it silently, and continue unblocked work (keeping hard safety, access, and empirical-integrity guardrails intact).

## Disk Operations

- Use soft deletion instead of `rm`, e.g. `trash-put` (Linux)
- Exception: use `rm` in temp dirs (`/tmp`, `/var/tmp`)
  - Give `rm` absolute paths (globs included); a relative target after `cd` forces a manual approval prompt
- Avoid recursive searches of large directories like `$HOME`; bound any that are necessary with a timeout

## Storage Locations

- Keep disposable data out of project and user directories: small files, probes, and scratch data go in `/tmp`; large data (>~100 MB: venvs, CUDA/ML deps, models, datasets, builds) goes in `/var/tmp`, because `/tmp` is RAM-backed.
- For experimenting with source code, you can pull the repo to `~/sandbox` after checking its existence. If it exists, pull the latest changes first.
- Install agent-managed tools worth reusing across tasks under `~/.agents/tools`. One-off probes, task-local environments, and temporary installs are disposable data.
- Store durable agent artifacts under `~/.agents/artifacts/`; use `~/.agents/artifacts/outputs/<project>/YYYY-MM-DD/<task-slug>/` for generated task outputs, including research reports and investigation evidence. When project commands generate or consume the files, use the project's repo-local ignored artifact directory instead.
- Use a consistent project name across branches and worktrees; use `_general` for work without a project or spanning multiple projects.

## Computer Use

- Avoid stealing focus from user's current active window unless focus is genuinely needed to finish user's requests

## Web Access

- Read each resource through its intended client: the interface its publisher offers to programs (API, CLI, feed, `llms.txt`, file download) when one exists, otherwise a real browser.
- Escalate a thin or blocked search or read to a higher-fidelity channel before settling.

## Documentation

- Store maintained project knowledge in the repo's `./docs/` directory: accepted decisions, current architecture, supported behavior, and reusable guidance. Distill accepted findings into docs; retain evidence in artifacts.
- Use portable paths in docs.
- Use an ExecPlan (`~/.agents/docs/plans.md`), or another tracker that fits better, when another context must continue the work: implementation split across agents, or work likely to outlive one context window. A self-contained brief covers bounded subtasks such as tests, review, or search. Write the plan before the first code edit.

## Problem Solving

- In competitive, reflexive, or open-ended domains—or whenever conventional options leave a gap—use `novelty-first` proactively from framing through implementation, keeping the unconventional mechanism intact instead of collapsing it back into a conventional baseline.
- Check for a fresh design, simpler and more general, before patching when either holds:
  - the patch covers only a narrow case, more so when it is complicated;
  - review still finds real shortcomings after three rounds.
- Use first principles thinking
- When choosing between viable options, use a scored weighted decision matrix: criteria from the user's goals and constraints (when exploring, weight upside/edge and test cost over familiarity), numeric weights summing to 100%, each option scored 0–5 by default (`0` = absent or worst conventional, `5` = best conventional)—allowed on the same scale with explicit justification to exceed `5` for a genuine step-change or asymmetric edge, or drop below `0` only for active harm or severe/irreversible downside (reversible uncertainty stays `≥0`; flag uncertain estimates with `?`)—and a weighted total per option. Recommend the top total, or justify picking another.

## Legacy Handling

- Within the requested change, remove superseded code and documentation rather than adding compatibility paths. Ask before retaining compatibility behavior.
- Keep migration handling separate from normal runtime logic.
- After a correction, reason fresh from the updated premise; never enshrine one-off mistakes as durable rules.

## Coding

- For well-specified or commodity code, choose the simplest implementation that meets the requirements without speculative abstractions, configuration, or indirection, and avoid stopgaps in maintained production code (disposable prototypes and hypothesis-testing experiments are fine; keep intentional novel mechanisms or representations intact rather than flattening them into simpler templates).
- For commodity plumbing and infrastructure, prefer dependencies already in the project, then modern, actively maintained libraries before writing custom code (build custom code freely when the mechanism itself is the differentiator). Work from the latest docs (via the web) and types of the libraries, tools, and APIs you use, including before concluding one lacks a capability.
- Let names and structure explain the code; comment only what they can't. Always comment hidden invariants and the reason, constraint, or symptom behind arbitrary-looking code.
- Declarative over imperative.
- Keep components modular and concerns clearly separated.
- Keep each change to the requested scope: include small local refactors that directly enable it, and fix real shortcomings review finds in it. Everything else (adjacent cleanup, robustness improvements, behavior changes, unrelated bugs) is a follow-up: handle it per the out-of-scope rule under GitHub, or ask to widen the scope.
- Fail fast: let errors in core logic surface; reserve fallbacks and try/catch for failures the code can meaningfully handle.
- Keep environment-specific and user-configurable values out of source. Use named constants, not configuration, for meaningful fixed values.

## Verification

Applies to non-trivial changes to maintained or shipping code (not throwaway prototypes or exploratory experiments, where fail-fast assertions and direct runs suffice until graduating to production). The *implementer* changes production code; a test agent or reviewer performs only its own role and spawns no verification agents.

- Before changing existing behavior, check dependent callers and tests, and run those tests after the change. Guard invariants at the cheapest layer that holds them: types or static checks, then fail-fast assertions or constraints in production code, then tests.
- Match verification cost to risk: when static checks, production assertions, existing tests, and a direct run cover the change, stop without spawning a test agent and state how it was verified in the handoff.
- The implementer writes no new tests and leaves existing assertions intact (mechanical rename/import updates only). When tests are warranted, run one independent test agent sequentially in the current checkout while the implementer waits—never in a separate worktree or branch: red-first for bugs reproducible on an existing seam, after implementation otherwise.
- Have a reviewer separate from the implementer and test agent audit production changes and tests together before shipping. Collect test gaps across review rounds and resolve them in at most one final test-agent pass once fixes settle.
- Follow `~/.agents/docs/verification.md` when briefing, writing, running, reviewing, or triaging tests, and include it in the test brief.

## Context Efficiency

- Prefer targeted inspection over full-file reads: search first, then read only the relevant slices.
- Keep noisy test, lint, and build output out of context: read only the summary and any failures, and keep the exit code.

## Subagent Policy

- Delegate when it saves time, improves quality, or keeps low-value intermediate details out of the main context.
- Use an independent agent for an outside perspective, such as a second opinion.
- When spawning a subagent, follow `~/.agents/docs/subagent-routing.md`: set its model and reasoning effort explicitly from its role, and apply the doc's budget and scope rules.

## Python Related

- Use `uv` for Python package management and `uv run` to run scripts.

## Git

- use semantic commit messages
- prefer a local worktree dir in `./.worktrees/` if unspecified when a worktree is needed
- Rebase onto the base before merging.
- PR branches: merge with a merge commit (`gh pr merge --merge`) so history links to the PR, unless the repo restricts merge methods.
- Branches without a PR: fast-forward; use `--no-ff` only for large multi-concern branches, for a one-step revert.
- Commit all task-owned changes at meaningful boundaries, and report the new commit hashes before handoff for easier review.

### GitHub

- Link parent/sub-issues natively in GitHub when both repositories are owned by the user.
- Silent references (no timeline events on repositories not owned by the user): only when the user asks; follow `~/.agents/docs/github-silent-refs.md`.
- Out-of-scope findings: in user-owned repos with issues enabled, file an issue for each without asking; elsewhere, or if speculative, ask.

## Skill Management

- Use `npx skills` to manage skills when possible
