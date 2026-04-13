# Design: govern-compat-import-authority-derivation

______________________________________________________________________

## Context

The previous convergence design still preserved two active policy surfaces: one authority catalog and
one duplicate compat-import rule list. The proof gate could detect drift, but the repository still
had to maintain the drift-prone shape.

This change removes the duplicate surface entirely. The proof gate becomes a projection over the
real authorities instead of a reconciler between parallel catalogs.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Enforce one canonical authority per governed compat concern.
- Keep `check_compat_imports` as the stable proof entrypoint while changing how it sources rules.
- Move typing governance to the python-version compatibility surface where it belongs.
- Retire dead residue such as the orphan `patches` ban.

**Non-Goals:**

- Introduce a third aggregate policy file for compat import governance.
- Expand the proof gate to unrelated import-boundary concerns.

______________________________________________________________________

## Decisions

- `compat_capability_authority` remains the only authority for compat wrapper ownership, raw
  provider bans, script TOML bans, and same-name shim bans.
- `py36_compat` becomes the only authority for typing-backport governance, including the canonical
  backport module, the disallowed stdlib symbols, the required runtime dependency, and root-level
  scan coverage such as `repo_path_bootstrap.py`.
- `check_compat_imports` derives its runtime configuration directly from those two policies and no
  longer implements policy-drift reporting.
- The repository retires `compat_imports.toml` instead of keeping an empty compatibility shell.

______________________________________________________________________

## Risks / Trade-offs

- This is a breaking change for any local tooling that overrides or parses `compat_imports`.
  Mitigation: the replacement authorities are explicit and already canonical in repo governance.
- `py36_compat` now owns some rules that are enforced by `check_compat_imports`.
  Mitigation: those rules are still python-version compatibility concerns, and the proof gate is only
  consuming the canonical policy rather than redefining it.

______________________________________________________________________

## Migration Plan

- Add typing-backport metadata to `py36_compat` and extend its loader/tests.
- Refactor `check_compat_imports` to derive bans and dependency requirements from canonical policy
  modules.
- Remove `compat_imports` policy files, loader/tests, and config/doc registrations.
- Validate the proof gate, targeted tests, generated governance mapping, and OpenSpec deltas.
