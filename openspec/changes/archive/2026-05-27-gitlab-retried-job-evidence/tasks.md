# Tasks: Preserve Retried GitLab Job Evidence

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-05-28

---

## Implementation

- [x] 1.1 Include retried GitLab jobs when failed job traces are requested.
- [x] 1.2 Sort captured job evidence rows so retried failures precede recovery rows.
- [x] 1.3 Add focused tests for endpoint construction, trace capture, ordering, and scanner closure.

## Verification

- [x] 2.1 Run focused GitLab evidence and remote CI opportunity tests.
- [x] 2.2 Run `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- [x] 2.3 Run OpenSpec, docs, layout, and changed-scope policy gates before archive and closeout.
