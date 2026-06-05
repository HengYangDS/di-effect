# Design: Pyan 2.6 Inner Scope Compatibility

---

## Context

The dependency refresh moved hosted CI to `pyan3==2.6.0`. The existing adapter already replaces
`ExecuteInInnerScope.__enter__` so unknown Python 3.12 generic scopes can be skipped instead of
crashing pyan. In pyan 2.6, the original `__enter__` also stores `self.inner_ns`, and the original
`__exit__` expects that attribute to exist.

---

## Goals / Non-Goals

**Goals:**

- Keep pyan enabled in architecture graph generation under the locked pyan 2.6 runtime.
- Preserve the third-party context-manager state expected by pyan `__exit__`.

**Non-Goals:**

- Change generated graph semantics.
- Add another architecture graph backend.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `architecture-modeling`

- Repo-local extensions retained:

  - The package-owned pyan compatibility adapter that shields repository architecture graphs from
    third-party analyzer scope drift.

- Rejected parallel workflow:

  - Skipping pyan in hosted CI would reduce architecture proof coverage and hide the compatibility
    issue instead of fixing it.

---

## Decisions

- Set `inner_ns` in the patched successful enter path, matching pyan 2.6 behavior before delegating
  exit handling back to pyan.
- Keep the skip path unchanged; when a scope is intentionally skipped, the adapter does not call the
  original pyan `__exit__`.

---

## Risks / Trade-offs

- The patch depends on a private pyan context-manager attribute, but this mirrors the supported
  release's own `__enter__` behavior and is covered by a focused regression test.

---

## Migration Plan

- Apply the compatibility patch, run focused pyan tests, run architecture graph generation, archive
  the delta, and retry hosted CI.

---

## Open Questions

- None.
