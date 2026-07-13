# Design: Canonical Hook Runtime Re-exec

---

## Context

Git invokes hook entrypoints through the shell-selected `python`. The global Python 3.14 baseline is
intentionally independent from the repository's Pixi host environment, so satisfying the 3.12 floor
does not establish that hook dependencies are importable.

---

## Goals / Non-Goals

**Goals:**

- Preserve one canonical hook bootstrap that selects the active or primary-worktree project
  interpreter before repo imports.
- Re-exec only when that executable differs from the current interpreter.
- Preserve the existing floor failure when no canonical fallback exists.

**Non-Goals:**

- Do not change the repository Python floor, Pixi environment layout, or hook APIs.
- Do not add a fallback dependency installation path to hooks.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The official change, status, validation, and archive lifecycle.

- Repo-local extensions retained:

  - The existing `.githooks/_hook/repo/interpreter.py` canonical-runtime resolver and the
    `proof-lane-execution` capability specification.

- Rejected parallel workflow:

  - A second Python bootstrap in each hook entrypoint would duplicate resolution semantics and
    create divergent failure behavior.

---

## Decisions

- Resolve the canonical candidate first. If the current interpreter is supported and is the same
  executable, or no canonical candidate exists, continue unchanged.
- If an available canonical candidate differs, re-exec once using the existing marker and preserve
  the hook arguments and repository `PYTHONPATH`.
- Treat the live `proof-lane-execution` capability as the sole semantic owner: this changes how an
  executable proof hook reaches its runtime, not runtime-readiness policy or global shell routing.

---

## Risks / Trade-offs

- A path comparison bug could cause an unnecessary re-exec loop. Canonical realpath comparison and
  the existing one-shot marker bound that risk; a focused test proves the divergent-executable case.
- A supported system interpreter without a discoverable canonical environment still runs in place.
  This preserves the existing non-breaking behavior rather than inventing a new failure mode.

---

## Migration Plan

- Add the focused failing expectation, then make the canonical resolver re-exec when required.
- Validate the hook interpreter tests, map governance, OpenSpec delta, and changed-scope policy.
- Archive the change through the official OpenSpec lifecycle after all evidence is green.

---

## Open Questions

- None. The behavior is bounded by the existing resolver, floor diagnostic, and re-exec marker.
