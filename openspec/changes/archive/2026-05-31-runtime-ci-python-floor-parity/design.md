# Design: runtime-ci-python-floor-parity

## Decision

The batch extends the existing `di-effect repo check config ci-runtime-policy` surface instead of
adding a new checker. Runtime guidance drift is part of CI/runtime parity because the same policy
already owns Python floor/default, portability lanes, hosted CI defaults, local emulators, optional
dependency posture, and CLI-framework proof gates.

## Boundary

The checker scans active guidance surfaces only:

- root onboarding and contributor surfaces;
- host projection summaries;
- `rules/**`;
- accepted ADRs;
- active guide and onboarding docs;
- active ecosystem planning docs;
- `.config/ci/README.md`.

It does not rewrite or reject archived history, generated documents, release notes, lock files, or
dependency-version examples. That preserves evidence history while still preventing current
operator or agent guidance from naming retired runtime authorities.

## Invariants

- `.config/tooling/repo/python_portability_authority.toml` remains the Python runtime and
  portability-lane authority.
- `tox.ini`, hosted GitLab/GitHub templates, and local emulator matrices are projections.
- Accepted ADR compatibility blocks that mention Python runtime compatibility must link to the
  Python portability authority.
- Active runtime guidance must not say `tox.ini` is the CI/Python matrix SSOT.
- Active Ruff/runbook fallback guidance must not reintroduce `Requires Python 3.7+` or
  `# Python 3.7+` runtime notes.
