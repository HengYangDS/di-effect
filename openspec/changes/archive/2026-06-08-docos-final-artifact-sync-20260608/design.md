# Design: docos-final-artifact-sync-20260608

## Context

DocOS uses Markdown records as human-maintained knowledge surfaces and tracked JSON files under
`docs/_meta/` as machine projections. After a long batch with several local task closeouts, replay
order can legitimately change derived catalog and fact-ledger payloads even when no human-authored
documentation remains dirty.

---

## Decision

Use the existing `di-effect docs artifacts control` command as the only mutation path for
`docs/_meta/catalog.json` and `docs/_meta/fact_ledger.json`, then prove consistency with
`di-effect docs artifacts control --check`.

---

## Boundaries

- The regenerated JSON files remain derived artifacts, not source documents.
- The lifecycle requirement belongs in `document-lifecycle`; no new capability or owner is added.
- This change does not alter navigation content, registry identity rules, or relation semantics.

---

## Proof

The phase is complete only when artifact generation, artifact check, docs fast checks, OpenSpec
archive checks, and the final closeout replay all pass.
