# Tasks: dependency-latest-stable-sweep-20260606

## Status

- State: active
- Progress: 6/7 completed
- Last Updated: 2026-06-06

---

- [x] 1. Inventory repo-wide Python, pre-commit, npm, Docker, and CI tool version surfaces.
- [x] 2. Compare direct Python dependencies and dev tools against current stable PyPI releases under
  Python 3.12+ constraints.
- [x] 3. Update safe latest-stable direct requirements, optional catalog facts, Prefect image tags,
  and LikeC4 npm tooling.
- [x] 4. Preserve compatibility ceilings for `packaging` and `dask` where latest stable upstream
  profiles are not yet compatible with newer lines.
- [x] 5. Regenerate requirements projections, Python lock files, and npm lock data.
- [x] 6. Validate requirements checks, focused tests, formatting, command literals, and OpenSpec
  policy.
- [ ] 7. Complete task closeout after maintainer direct push and remote CI verification.
