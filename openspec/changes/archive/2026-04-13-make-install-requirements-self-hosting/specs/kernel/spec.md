# Delta for kernel

---

## ADDED Requirements

### Requirement: Install Requirements Entrypoint Is Self-Hosting

The repository kernel MUST keep `di-effect env install` bootstrap-safe, even when its underlying
repo-local shell runs from a bare interpreter without importing the shared CLI runtime layer first.

#### Scenario: clean interpreter resolves the canonical requirements path

- GIVEN `di_effect_tooling.cli`, `click`, and `typer` imports are unavailable in the active
  interpreter
- WHEN an operator runs `di-effect env install --group dev --print-path`
- THEN the command MUST resolve the canonical requirements file path and exit successfully
- AND the script MUST keep delegating requirements resolution to the canonical package-owned
  requirements-management logic

#### Scenario: install command preserves lock-first behavior

- GIVEN an operator runs `di-effect env install --group dev --require-lock`
- WHEN the matching lockfile exists
- THEN the command MUST install from the lockfile instead of silently floating to a `.txt`
  requirements manifest
