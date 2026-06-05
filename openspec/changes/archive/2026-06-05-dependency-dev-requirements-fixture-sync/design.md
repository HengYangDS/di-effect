# Design: Dependency Dev Requirements Fixture Sync

---

## Context

The dependency refresh regenerated `.config/requirements/requirements-dev.txt` and
`.config/requirements/requirements-dev.lock` with `docformatter==1.7.8` constrained below Python
3.14. The focused fixture still asserted `docformatter==1.7.5` and required the old `untokenize`
transitive dependency to remain present.

---

## Goals / Non-Goals

**Goals:**

- Align the fixture with the generated dev requirements and lock projections.
- Preserve proof that `docformatter` stays out of Python 3.14.

**Non-Goals:**

- Change dependency resolution behavior.
- Introduce new Python 3.14 support.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `runtime-readiness`

- Repo-local extensions retained:

  - The repo-local spec-delta gate that requires OpenSpec evidence for governed code changes.

- Rejected parallel workflow:

  - A separate capability for test fixtures would duplicate the dependency readiness owner.

---

## Decisions

- Extend `runtime-readiness` because generated dependency projections and their proof fixtures are
  part of the same runtime-readiness evidence surface.
- Do not require `untokenize` in the lock fixture because the current generated lock no longer
  carries that transitive dependency.

---

## Risks / Trade-offs

- Fixture-only scope could look too small for an OpenSpec delta; keeping the delta under the
  existing runtime-readiness owner avoids a new capability and satisfies the repository proof gate.

---

## Migration Plan

- Update the fixture, run the focused test, archive this delta, and rerun strict pre-push.

---

## Open Questions

- None.
