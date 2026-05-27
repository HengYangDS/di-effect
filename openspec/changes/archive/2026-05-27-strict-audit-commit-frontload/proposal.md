# Proposal: Strict Audit Commit Frontload

---

## Why

The 2026-05-27 push proof for `fix(skills): route retained text evidence` was blocked locally before
any remote runner executed. The failing check was the pre-push full-policy strict Vale lane, which
found deterministic prose violations in archived OpenSpec Markdown. The same files had passed the
default pre-commit fast lane because strict Vale was only enforced by full/scheduled policy and the
fast pre-commit prose hook did not cover `openspec/changes`.

This is a gate placement defect. Commit-time gates should catch deterministic changed-file prose
violations before a task reaches push, while push should remain the publication and global
consistency guard.

---

## What Changes

In scope:

- Clean the strict Vale violations already found in archived OpenSpec prose.
- Extend the existing `strict-audits` command with explicit Markdown file scope for `--mode vale`.
- Add a fast and full pre-commit hook that runs strict Vale on changed Markdown under `docs`,
  `rules`, `examples`, `openspec/changes`, and root `README.md`.
- Add tests proving explicit file scope uses the strict Vale SSOT and cannot accidentally run other
  strict audit modes.
- Update the proof baseline specification to require commit-time strict prose coverage for changed
  OpenSpec proposal/archive prose.

Out of scope:

- Exempting any strict prose rule.
- Replacing Vale or introducing a second prose checker.
- Running full strict audits on every commit.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-audit-commit-frontload; reuse=extend; change=pre-commit must run
  the strict Vale rule set against changed governed Markdown, including OpenSpec change/archive
  prose, before push-time full policy; facet:lifecycle=runtime; facet:surface=cli;
  facet:consumer=human; facet:authority=repo-local

---

## Impact

- Affected code/config/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cli/audits.py`
  - `tests/unit/di_effect_tooling/docs/quality/test_strict_audits.py`
  - `.pre-commit-fast.yaml`
  - `.pre-commit-config.yaml`
  - archived OpenSpec prose files reported by strict Vale

- Risk:

  - Commit-time cost increases only when governed Markdown prose is staged.

---

## Validation

- Focused strict-audit unit tests.
- Explicit strict Vale file-scope command on the repaired archived files.
- Fast pre-commit hook execution for `strict-vale-changed`.
- OpenSpec validate/spec-deltas/archive checks.
- Changed-scope policy and final pre-push proof.
