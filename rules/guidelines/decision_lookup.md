# Layer 1: Decision Lookup (AI Agent Quick Reference)

---

## Checklist

### Decision Matrix (Summary)

Use the full matrix for detailed, project-specific guardrails
([Full Decision Matrix (Reference)](appendices/full_decision_matrix_reference.md)).

- Default to the simplest design; compose behaviors; abstract on the third duplication.
- Keep contracts explicit: types, Result/Effect, and DI markers at boundaries.
- Use stable import paths and the compat boundary; do not add call-site version checks.
- Optimize only with evidence; preserve testability and observability.

### Before Commit Checklist

Run the canonical gates from the [runbook registry](../../docs/guides/reference/runbook-registry.md)
([SSOT Reference Map](appendices/ssot_reference_map.md)):

- Policy gate
- Test gate
- Lint/format/coverage gates
- Matrix gate (when multi-version impact)
- Fast-iteration/diff-selection gates (when iterating)

If the runbook is unavailable, use the fallback commands in
[Operational Flags and Commands](appendices/operational_flags_and_commands.md).

#### Verify:

- OK: Policy gate green
- OK: All tests green
- OK: Coverage >= 95% (line), >= 90% (branch)
- OK: Lint/format clean
- OK: Code reduced OR complexity justified

Conditional gates (run when relevant; IDs in
[SSOT Reference Map](appendices/ssot_reference_map.md)):

- SSOT docs edits
- Dependencies/pyproject changes
- CLI scripts/options changes
- Diff coverage gating
- Mutation tests (opt-in)
- Repo hygiene scripts (when artifacts drift)

#### Commit Cadence (Control Plane)

Use the control-plane git automation to keep commits small, isolated, and traceable:

- One task per commit; do not mix multiple task scopes.
- Keep commits small; respect
  [`.config/tooling/agents/git.toml`](../../.config/tooling/agents/git.toml) limits and split if
  exceeded.

- Do not commit when the task is blocked or unclaimed.
- Avoid staged leftovers; keep the index clean before commit.
- Prefer `branch_strategy=agent` or `branch_strategy=task` for multi-agent safety.
- Run policy/test gates before merge or release; commit automation is not a substitute.
