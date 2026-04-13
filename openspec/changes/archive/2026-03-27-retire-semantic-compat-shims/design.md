# Design: Retire semantic compatibility shims

______________________________________________________________________

## Context

The repository already introduced semantic identifier review so vague names such as `helpers`,
`utils`, and similar buckets cannot persist without explicit review. Two import aliases remain as
approved compatibility surfaces because downstream callers may still import them:

- `di_effect_dataeng.csv_utils`
- `di_effect_perf.async_utils`

Current policy already requires a canonical candidate module, canonical import path, owner,
bounded sunset, and public migration notice. The missing contract is lifecycle ownership. Without a
linked active change, a shim can satisfy local metadata yet still survive indefinitely as "known
legacy".

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Bind every semantic compatibility-surface exception to one active OpenSpec change slug.
- Keep the compatibility-surface contract path-independent by referencing the change slug instead of
  an ad hoc file path.
- Reuse existing OpenSpec completeness gates instead of inventing a second artifact validator.
- Keep the two remaining shims explicitly temporary and retirement-bound.

**Non-Goals:**

- Do not add a general compatibility-shim registry outside semantic identifier review policy.
- Do not make semantic identifier review responsible for validating full OpenSpec artifact
  completeness.
- Do not change the public migration notice format beyond what the existing check already requires.

______________________________________________________________________

## Decisions

### Bind compatibility surfaces to active change slugs

Each `compatibility_surface` policy row records `change_slug`. The slug is the semantic lifecycle
identity for the retirement effort. The filesystem path remains derived as
`openspec/changes/<slug>/`.

### Keep legacy import residue under the same compatibility-surface inventory

If the repository temporarily needs to keep any legacy import usage for compatibility proof or
migration fixtures, those paths are recorded on the same compatibility-surface row as
`allowed_legacy_import_paths`. This prevents a second exception registry for deprecated imports.

### Keep proof ownership split across existing gates

`check_semantic_identifier_review` validates that the referenced active change directory exists.
`check_openspec_change_completeness` remains the authoritative gate for proposal/design/tasks/spec
completeness. This avoids duplicating OpenSpec lifecycle logic inside the naming checker.

### Treat compatibility rows as temporary lifecycle contracts, not historical precedents

A compatibility-surface row remains valid only while the shim exists and the linked active change is
open. Once the shim is removed, the row must disappear instead of becoming archived naming lore.
Governance hardening is therefore only the first phase of this change, not closeout.

### Preserve public migration evidence as a separate proof surface

The migration notice stays in user-facing docs. Policy continues to verify that the notice contains
legacy import, canonical import, and sunset fragments. The active change adds implementation
ownership; it does not replace migration notice obligations.

### Reuse public import contracts as the reintroduction guard

The existing `check_public_import_contracts` gate already scans docs, examples, and Python source
surfaces for import-path drift. It now also blocks deprecated compatibility module imports unless
the current file path is explicitly allowlisted on the compatibility-surface row. This keeps one
proof lane for public import semantics instead of adding a second deprecated-import scanner. The
same gate also fails stale allowlist paths once they no longer import the legacy module, so the
temporary exception surface cannot fossilize after migration.

______________________________________________________________________

## Verification

- `python -m scripts.checks.check_semantic_identifier_review`
- `python -m scripts.checks.check_public_import_contracts`
- `python -m scripts.checks.check_openspec_change_completeness`
- `python -m scripts.checks.check_non_semantic_naming`
- `python -m scripts.checks.check_doc_naming`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_semantic_identifier_review_policy.py tests/unit/scripts/test_check_semantic_identifier_review.py tests/unit/scripts/test_check_public_import_contracts.py tests/unit/scripts/test_run_policy.py`
