# Design: ci-quality-advisory-proof-lanes

---

## Boundary

The hosted test job remains the general test lane. It still runs with `--no-cov-fail`, but it now
emits coverage JSON so the advisory quality command can report follow-up quality signals without
becoming the blocking repository-wide coverage threshold.

The `tox` lint environment delegates to repo-owned quality wrappers. This keeps local tox usage on
the same command-plane policy surface as CI and pre-push rather than preserving direct `ruff` or
`mypy` invocations as separate quality authority.

The mypy config cleanup removes broad retired ignore patterns and leaves targeted ignores for
third-party modules without shipped type information only. That makes the quality wrapper responsible
for proving the active baseline instead of inheriting historical blanket skips.

---

## Non-Goals

- Do not add a second blocking coverage policy.
- Do not replace hosted policy jobs.
- Do not make tox a dependency authority.
- Do not add compatibility ignores for removed Python epochs.
