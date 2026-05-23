# Proposal: Harden Strict Audit Cache Scope

---

## Why

Strict-audit cache hits are supposed to skip expensive proof lanes when the inputs for the selected
audit mode have not changed. The current repo-state shortcut treats every Markdown file in the
repository as an invalidator for Markdown strict-audit modes, while the actual strict-audit commands
only scan the configured strict scopes.

This makes unrelated skill Markdown edits invalidate Vale and markdownlint cache entries, forcing
slow full prose lint runs during policy closeout and remote CI.

---

## What Changes

In scope:

- Derive strict-audit repo-state cache globs from the configured strict audit scopes.
- Keep Python and Markdown strict-audit modes separated by their real command inputs.
- Add tests proving unscoped skill Markdown does not invalidate strict-audit Markdown cache state.

Out of scope:

- Replacing Vale, markdownlint, mdformat, Ruff, mypy, or ty.
- Changing strict-audit command scope, diagnostics, or baseline refresh semantics.
- Changing CI resource scheduling.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=strict-audit-cache-scope; reuse=extend; change=strict-audit repo-state
  cache validity follows configured strict-audit scope instead of all repository Markdown;
  facet:lifecycle=validation; facet:surface=cli

---

## Impact

- Affected code/tests:

  - `di-effect repo check quality strict-audits`
  - `di-effect policy run --profile fast-cached --working-tree-scope`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cache.py`
  - `tests/unit/di_effect_tooling/docs/quality/test_strict_audits.py`

- Interfaces, migrations, or operational risks:

  - Existing cache entries remain valid when their stored repo-state matches the narrower scoped
    invalidation contract.
  - Governed strict-audit scope changes still invalidate cache entries through config/runtime
    fingerprints.
