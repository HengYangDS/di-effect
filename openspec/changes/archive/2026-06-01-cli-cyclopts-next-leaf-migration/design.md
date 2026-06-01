# Design: CLI Cyclopts Next Leaf Migration

---

## Decision

Migrate `repo.changed-scope.paths` to `kind = "cyclopts_app"` and keep the root command plane
Typer-backed. The command remains a package-owned leaf app; command-plane delegation loads the
Cyclopts app through the existing `cyclopts_app` binding.

## Rationale

- The existing pilot has already proven branch-governance leaves. A changed-scope read-only leaf
  broadens coverage without touching mutating git or remote operations.
- `repo.changed-scope.paths` has a small option surface, clear exit-code behavior, and focused
  tests, so parity can be proved without relying on broad CI as the first detector.
- The command uses shared config/log-json options, making it a useful test of
  `prepare_cyclopts_callback_args(...)` outside the branch-governance cluster.
- Expanding the declared pilot list preserves the current governance model: Cyclopts remains bounded
  and every migrated command must be explicitly declared.

## Boundaries

- The public command stays `di-effect repo changed-scope paths`.
- The command remains read-only; it only prints a bound changed-scope projection.
- Config/env defaults must not override explicit CLI tokens.
- No forwarding wrappers, alias shells, or duplicate command entrypoints are introduced.
- Typer remains the active global framework; Cyclopts remains a bounded pilot.

## Reuse Decision

reuse=extend: extend the existing Cyclopts runtime adapter, prepared-callback helper, and
command-plane `cyclopts_app` binding rather than adding a new migration harness.
