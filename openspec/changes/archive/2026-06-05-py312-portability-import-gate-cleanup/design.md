# Design: py312-portability-import-gate-cleanup

---

## Boundary

The portability-import gate is the active Python 3.12 import proof. It should not expose
compatibility-era naming in active execution paths, cache profiles, or target routing helpers.

`typing_extensions` is a retired typing backport in the current epoch. The gate rejects direct
imports by default. If a future typing surface becomes necessary, it must be introduced through a
new governed policy contract rather than by reviving the old dependency-acceptance lane.

---

## Non-Goals

- Do not rewrite archived OpenSpec or release history.
- Do not remove negative-control fixtures that prove retired markers fail.
- Do not change the Python runtime floor or tox matrix projection behavior.
