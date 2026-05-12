# Tasks: Harden Architecture Graph CI

---

## Status

- State: implemented
- Progress: 12/12 completed
- Last Updated: 2026-05-12

---

## Change Preparation

- [x] 0.1 Confirm the remote failure signature: `output_format` in the architecture graph job.
- [x] 0.2 Route the invariant to `architecture-modeling` with explicit subject/reuse metadata.
- [x] 0.3 Record the design decision to make full graph execution a required local proof when the
  graph workflow itself changes.

---

## Implementation

- [x] 1.1 Pass canonical `output_format` arguments from architecture orchestration into pyan.
- [x] 1.2 Pass canonical `output_format` arguments from architecture orchestration into pyreverse.
- [x] 1.3 Persist failed-step summary entries when supported graph-step exceptions occur.
- [x] 1.4 Suppress pyan info/debug analyzer chatter while preserving warnings.
- [x] 1.5 Add regression coverage for argument shape, summary-on-exception, and pyan log filtering.
- [x] 1.6 Update the feature-delivery skill reference with CI/architecture drift validation
  guidance.

---

## Validation

- [x] 2.1 Run focused architecture graph tests and ruff checks.
- [x] 2.2 Run full architecture graph generation locally, not only changed-only skip.
- [x] 2.3 Run GitLab local `architecture` job and inspect warning/error output.
