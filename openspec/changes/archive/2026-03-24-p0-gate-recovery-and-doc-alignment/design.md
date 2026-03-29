# Design: P0 gate recovery and doc alignment

---

## Context

This recovery change spans governance policy wiring, BOM and line-ending
enforcement, OpenSpec maintenance, and blueprint status documentation. The
original gate recovery work closed the immediate failures, but changed-only
policy execution still had one correctness gap: when the BOM gate could not
accept all changed targets as inline argv entries, `run_policy` fell back to a
full-tree scan and surfaced historical repository debt unrelated to the active
change set.

---

## Goals / Non-Goals

**Goals:**

- Keep `run_policy --mode fast --changed-only` scoped to the actual changed
  files even under large change sets.

- Reuse the repository's existing changed-files manifest and git helper
  contracts instead of inventing a parallel fallback path.

- Leave the BOM policy itself strict; only correct the transport mechanism for
  changed-only scope.

**Non-Goals:**

- Relax BOM or CRLF enforcement for the repository.
- Rewrite the general changed-only orchestration model.
- Introduce a new artifact or manifest format for policy execution.

---

## Decisions

- Reuse `DI_EFFECT_CHANGED_FILES_MANIFEST` as the contract between
  `run_policy.py` and child checks when the changed-only file list is already
  known.

- Teach `check_bom.py` to honor that manifest-scoped git helper path when no
  explicit file argv is provided.

- Persist the manifest once from `run_policy.py` and expose it through the
  child-process environment so other checks can reuse the same contract later.

- Add focused regression tests at the script level rather than duplicating the
  behavior in a separate integration harness.

---

## Risks / Trade-offs

- [Risk] A stale manifest path could leak into child processes. -> Mitigation:
  clear the manifest env when changed-only mode is disabled and rewrite the
  manifest per run.

- [Risk] Manifest-scoped checks might silently skip deleted or unsupported
  files. -> Mitigation: keep existing path resolution behavior, which ignores
  nonexistent paths and non-text suffixes consistently with inline target mode.

- [Risk] The recovery change could drift from the documented blueprint status.
  -> Mitigation: update bp-008 and bp-016 in the same change set and validate
  with `run_policy --mode fast --changed-only`.
