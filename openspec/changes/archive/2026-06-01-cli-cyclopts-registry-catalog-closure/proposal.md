# Proposal: CLI Cyclopts Registry Catalog Closure

---

## Why

The optional dependency Cyclopts migration correctly changed command-plane metadata, but hosted
Python portability lanes found a stale catalog contract that local changed-scope validation did not
frontload. That means the migration was structurally correct but the proof routing was incomplete:
the broad hosted suite became the first detector for a stale command-kind expectation.

This change closes that gap by binding CLI framework pilot and command-plane registry payload edits
to the focused catalog and pilot registration tests that prove the command-kind contract.

---

## What Changes

In scope:

- Fix the stale callable-only catalog test expectation for
  `repo.check.dependencies.optional-extras`.
- Route CLI framework policy and command-plane registry payload changes to catalog, Cyclopts pilot,
  and policy loader contract tests in changed-scope test selection.
- Record the runtime-readiness invariant that hosted portability suites must not be the first proof
  lane for stale command-plane catalog expectations.

Out of scope:

- Migrating additional Typer commands to Cyclopts.
- Changing the active root CLI framework.
- Reworking the full changed-scope planner.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=command-plane-catalog-changed-scope-proof; reuse=extend;
  change=frontload focused registry catalog and Cyclopts pilot proof for CLI framework and
  command-plane registry payload changes; facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.tests.changed.selection`
  - `di_effect_tooling.tests.changed.targets.surface`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/tests/changed/test_surface_targets.py`
  - `openspec/specs/runtime-readiness/spec.md`

- Interfaces, migrations, or operational risks:

  - Changed-scope test runs will select a small additional contract set when CLI framework policy or
    command-plane registry payload files change.
