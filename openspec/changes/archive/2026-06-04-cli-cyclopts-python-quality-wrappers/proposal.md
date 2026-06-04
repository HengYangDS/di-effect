# Proposal: CLI Cyclopts Python Quality Wrappers

---

## Why

The Python quality command family still kept its primary wrappers on the Typer adapter while nearby
quality gates and OpenSpec gates were already governed Cyclopts pilot leaves. That left high-traffic
policy commands split across parser frameworks and made Cyclopts migration progress depend on manual
inventory instead of registry-backed proof.

## What Changes

- Migrate `repo.check.quality.ruff`, `repo.check.quality.ty`, `repo.check.quality.mypy`,
  `repo.check.quality.pydoclint`, `repo.check.quality.docstr-coverage`, and
  `repo.check.quality.docformatter` to Cyclopts leaf apps.
- Preserve each wrapper's existing runner, cache behavior, target-file expansion, command-line
  options, and Python runtime guards.
- Add a small shared Cyclopts prepared-command helper for local runner dispatch.
- Add the migrated commands to the bounded Cyclopts pilot set.
- Update command-plane registry kinds, help lock, and focused tests for the migrated quality leaves.

## Non-Goals

- No global Typer replacement.
- No behavior change to Ruff, ty, mypy, pydoclint, docstr-coverage, or docformatter execution.
- No migration of multi-command doctor or control-plane roots in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-python-quality-wrappers; reuse=extend; change=Python quality
  wrappers become bounded Cyclopts pilot leaves while preserving runtime and policy behavior.
