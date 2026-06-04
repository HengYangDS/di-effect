# Design: Pre-Push Strict Audit Cleanup

---

## Decision

Keep the existing full pre-push strict-quality policy. The fix is local to the two reported
surfaces: annotate the test-only fake functions and run the repository Markdown formatter on the
archived proposal that drifted.

## Rationale

The full pre-push lane is the right place to catch combined unpublished history before remote
mutation. The failure did not require a new checker; it showed earlier commits had not been checked
against the final publication range. The durable response is to repair the exact strict-audit
findings and record that this class remains part of protected publication proof.

## Validation

- Run the focused Cyclopts runtime test.
- Run Ruff against the changed test file.
- Run docs fast against the formatted archived proposal.
- Run OpenSpec validation, spec-deltas, and fast-cached policy before archive and commit.
