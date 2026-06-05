# Tasks: githook-env-fallback-removal

## Status

- State: archived
- Progress: 6/6 completed

---

- [x] 1. Delete `.githooks/_hook/repo/env.py`.
- [x] 2. Route hook runtime consumers to canonical repo env and stdlib text helpers.
- [x] 3. Remove deleted surface tags, changed-test routing, and text-boundary allowlist entries.
- [x] 4. Update policy/layout tests so the deleted hook env surface is not a valid fixture.
- [x] 5. Add residue-boundary guard coverage for retired hook-local env fallback markers.
- [x] 6. Update live OpenSpec specs and archive the matching deltas.
