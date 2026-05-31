# Design: Rules Link Label Test Alignment

---

## Decision

Keep the policy behavior from the previous batch and update the full-suite default-loading test to
assert `Tao source text` for `system/tao.md` path labels.

---

## Rationale

The failing GitLab portability jobs proved the policy loaded the intended value, while the test
still encoded the old label. The correct fix is to align the assertion with the policy-owned
canonical label, not to weaken the new link-label governance.

---

## Validation

- Run the formerly failing focused test.
- Run the reference-label and guide checker tests.
- Run OpenSpec validation, docs fast checks, and changed-scope policy before closeout.
