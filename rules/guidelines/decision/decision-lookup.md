# Decision Lookup

Fast route for common engineering choices. Use linked owners for detail and authority.

---

## Contract

| Field     | Resolution                                                                                                                |
| --------- | ------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [Scope and Boundary](scope-boundary.md), and linked SSOT/runbook owners.   |
| Trigger   | A common design, gate, commit, or implementation route must be selected quickly.                                          |
| Action    | Choose the smallest owner-preserving route, then run the narrowest gate that proves the selected risk surface.            |
| Evidence  | Gate output from the runbook, changed-scope proof, and control-plane task/commit state when committing.                   |
| Stop      | Missing owner, mixed task scope, stale control-plane state, public API impact without ADR/DEC, or fallback command drift. |

---

## Decision Routing

Use the full matrix for detailed, project-specific guardrails
([Full Decision Matrix Reference](../reference/full-decision-matrix-reference.md)).

- Start with the smallest design; compose behaviors; abstract on the third duplication.
- Keep contracts explicit: types, Result/Effect, and DI markers at boundaries.
- Use stable import paths and the Python-portability boundary; do not add call-site version checks.
- Optimize only with evidence; preserve testability and observability.

---

## Pre-Commit Gate Route

Run the canonical gates from the
[runbook registry](../../../docs/guides/reference/runbook-registry.md)
([SSOT Reference Map](../reference/ssot-reference-map.md)):

- Policy gate
- Test gate
- Lint/format/coverage gates
- Matrix gate (when multi-version impact)
- Fast-iteration/diff-selection gates (when iterating)

If the runbook is unavailable, use the fallback commands in
[Operational Flags and Commands](../reference/operational-flags-and-commands.md).

### Required Gate Evidence

- OK: Policy gate green
- OK: All tests green
- OK: Coverage >= 95% (line), >= 90% (branch)
- OK: Lint/format clean
- OK: Code reduced OR complexity justified

Conditional gates (run when relevant; IDs in
[SSOT Reference Map](../reference/ssot-reference-map.md)):

- SSOT docs edits
- Dependencies/pyproject changes
- CLI command/options changes
- Diff coverage gating
- Mutation tests (opt-in)
- Repo hygiene commands (when artifacts drift)

### Commit Cadence (Control Plane)

Use the control-plane git automation to keep commits small, isolated, and traceable:

- One task per commit; do not mix multiple task scopes.
- Keep commits small; respect [`.config/tooling/control_plane/git.toml`][config-control-plane-git]
  limits and split if exceeded.
- Do not commit when the task is blocked or unclaimed.
- Clear staged leftovers; keep the index clean before commit.
- For multi-agent safety, use `branch_strategy=agent` or `branch_strategy=task`.
- Run policy/test gates before merge or release; commit automation is not a substitute.

[config-control-plane-git]: ../../../.config/tooling/control_plane/git.toml
