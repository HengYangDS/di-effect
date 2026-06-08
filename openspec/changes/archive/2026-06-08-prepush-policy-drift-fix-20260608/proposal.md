# Proposal: Pre-push Policy Drift Fix

---

## Why

The maintainer publication attempt for the dependency refresh branch passed changed tests but failed
the full pre-push policy gate before any remote mutation. The failed gate reported three local drift
classes:

- live OpenSpec spec files needed repository Markdown formatter normalization;
- two test modules used parent-package submodule projection imports instead of direct full-module
  namespace imports;
- the generated quality tooling inventory Markdown projection was stale after the current command
  and policy surface convergence.

These are publication blockers, not dependency-version policy changes. They need a local task
closeout so the next maintainer push can run the same full policy gate cleanly before remote CI.

## What Changes

In scope:

- Format the reported live OpenSpec spec files with `di-effect docs format markdown`.
- Replace the reported test module namespace imports with direct full-module imports.
- Regenerate the tracked quality tooling inventory projection.
- Archive the repair against the existing formatter, import-style, and quality-inventory proof
  contracts.

Out of scope:

- Changing dependency pins, Python runtime floor, or dependency resolution constraints.
- Weakening pre-push policy or bypassing full policy.
- Publishing task or integration branches.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=prepush-live-spec-format-drift; reuse=extend; change=pre-push
  Markdown format failures on live OpenSpec specs are closed through the repository formatter;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local
- `proof-lane-execution`: subject=prepush-import-style-drift; reuse=extend; change=full pre-push
  import-style failures in tests are closed by direct full-module namespace imports while preserving
  existing aliases; facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local
- `proof-baseline`: subject=quality-inventory-publication-sync; reuse=extend; change=full pre-push
  requires generated quality inventory projections to match the current command and policy surface
  graph before protected branch publication; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local
- `repo-ontology-governance`: subject=repo-ontology-live-spec-format-drift; reuse=extend;
  change=pre-push Markdown format failures on the repo ontology live spec are closed through the
  repository formatter without changing ontology ownership; facet:lifecycle=validation;
  facet:surface=docs; facet:authority=repo-local

## Impact

- `docs/_generated/quality_tooling_inventory.md`
- `openspec/specs/kernel/spec.md`
- `openspec/specs/proof-baseline/spec.md`
- `openspec/specs/proof-lane-execution/spec.md`
- `openspec/specs/repo-ontology-governance/spec.md`
- `openspec/specs/document-lifecycle/spec.md`
- `tests/unit/di_effect_stdlib/test_config_extra.py`
- `tests/unit/di_effect_tooling/repo/policy/runtime/test_preflight_cache.py`
