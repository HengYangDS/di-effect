# Proposal: CLI Framework Policy Test Fix

---

## Why

The `repo.changed-scope.paths` Cyclopts pilot migration reached hosted GitLab, but the portability
unit suite found a stale policy-default snapshot test that the local focused validation set had not
included. The repository already has a checker that rejects undeclared Cyclopts bindings; the missed
failure was a proof-selection gap for the policy loader snapshot test.

## What Changes

In scope:

- Update the CLI framework policy loader default test so it includes `repo.changed-scope.paths` in
  the bounded Cyclopts pilot list.
- Validate the repair with the exact previously failing test plus adjacent Cyclopts pilot and CLI
  framework policy tests.
- Record the proof-selection expectation in `runtime-readiness` so future Cyclopts pilot additions
  validate policy TOML, command registry binding, and policy loader snapshots together.

Out of scope:

- Additional Cyclopts command migration.
- Global Typer-to-Cyclopts replacement.
- Changing command-plane registry semantics or the active framework decision.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-proof-selection; reuse=extend; change=the CLI
  framework Cyclopts pilot proof must include policy loader snapshot tests when the pilot command
  set changes, so hosted portability suites do not remain the first place stale policy expectations
  are discovered; facet:surface=cli; facet:lifecycle=validation

## Impact

- Tests:

  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
