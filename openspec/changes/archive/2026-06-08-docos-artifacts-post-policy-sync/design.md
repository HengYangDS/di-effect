# Design

---

## Boundary

`docs/_meta/catalog.json` and `docs/_meta/fact_ledger.json` are generated control artifacts. The
repair runs `di-effect docs artifacts control` and commits the resulting deterministic diff; it does
not edit registry or fact rows manually.

## Proof

`di-effect docs artifacts control --check` validates the refreshed artifacts, and pre-push full
policy re-runs the same gate before publication.
