## Context

The default di-effect commit hook selects `.pre-commit-fast.yaml`; the canonical full lane has a
manual gitleaks scan. Consequently the ordinary local commit path has no versioned staged-index
credential check.

## Decision

Add the same aliased `gitleaks-staged` hook to both the default fast and canonical full pre-commit
configurations. The hook executes `gitleaks protect --staged` with `.gitleaks.toml`, `--redact`, and
`--no-banner`. Preserve the full configuration's existing manual gitleaks hook and its local wrapper
contract.

The hook configuration is the portable primary defense. The macOS-only `credential-governance
scan-staged` remains an external supplemental control and is not embedded in the Python hook
runtime, preserving the existing loader and contributor/CI portability.

## Alternatives Considered

- Add only the full-lane hook: the default fast path still bypasses the guard.
- Replace the manual scan: changes the established full-tree maintenance workflow.
- Add host-scanner calls to `.githooks/pre-commit`: makes a host utility a repository requirement
  and changes a stable runtime boundary.

## Failure and Rollback

A policy finding blocks the current commit stage before the remaining hook chain and redacts matched values.
False positives are corrected in `.gitleaks.toml`, preferring stable path-and-pattern policy over
one-off fingerprints. Rollback removes the two alias blocks in the same change; manual and hosted
binary scan behavior remains unchanged.
