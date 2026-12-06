# Verification

Rules for writing, running, and triaging tests, reached from the Verification section of `~/.agents/AGENTS.md`.

- When an independent test fails, decide whether the code or the test misreads the requirement, and fix that side.
- Test observable behavior and stable contracts, not incidental implementation details. Tests should survive behavior-preserving refactors and rewrites; test internals only when they encode intentional, stable invariants.
- Size tests to the change's risk, not its surface: one test per distinct behavior, at the highest stable layer that exposes it. Avoid overlapping tests. Prefer table-driven tests for input validation.
- Use bounded test timeouts appropriate to the operation; distinguish slow tests from hung tests.
- Run tests scoped to the change by default. Run the full suite only when the blast radius is wide, and if it is slow (>10s), only once when ready to finish.
