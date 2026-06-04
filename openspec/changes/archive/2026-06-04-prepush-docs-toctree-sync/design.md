# Design: Pre-Push Docs Toctree Sync

---

## Decision

Use the existing `di-effect docs toctree` generator. The generated `docs/_generated/all_docs.rst`
projection is refreshed from tracked docs; no hand edits are made to the projection.

## Rationale

The full policy gate already knows how to detect stale toctree output and gives the repair command.
The correct fix is to rerun the generator and record the invariant in the existing document
lifecycle capability instead of adding a parallel docs authority.

## Validation

- Run `di-effect docs toctree`.
- Run docs fast on the generated toctree and OpenSpec change docs.
- Run OpenSpec validation and spec-deltas.
- Run skill checks and fast-cached policy before archive and commit.
