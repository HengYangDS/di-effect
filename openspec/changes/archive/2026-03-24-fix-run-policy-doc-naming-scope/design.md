# Design: Fix run policy doc naming scope

---

## Context

`run_policy.py` currently invokes the document naming gate too broadly, which causes SSOT naming enforcement to scan legacy documentation outside the intended `docs/ssot` boundary. That misaligns the policy runtime with the repository's SSOT-02 governance scope.

---

## Goals / Non-Goals

**Goals:**

- Restrict doc naming enforcement to the SSOT surface under `docs/ssot`.
- Preserve the existing naming rule and step wiring everywhere else.
- Keep the fix small enough to validate through existing policy tests.

**Non-Goals:**

- Rename legacy documents outside the SSOT boundary.
- Change the naming regex or rule semantics.
- Redesign the rest of the policy pipeline.

---

## Decisions

- Patch only the command construction in `run_policy.py` so `check_doc_naming.py` executes with `--root docs/ssot`.
- Leave the underlying doc naming check unchanged to avoid duplicating policy logic.
- Verify the narrowed scope with policy tests and a targeted run of the naming step.

---

## Risks / Trade-offs

- [Risk] A narrow scope patch can accidentally drop required targets. -> Mitigation: preserve existing argument forwarding and validate with policy tests.
- [Risk] Legacy docs outside SSOT may still carry bad names. -> Mitigation: treat those as separate cleanup work instead of letting them distort SSOT governance.

---

## Migration Plan

1. Update the `run_policy.py` naming-step invocation to target `docs/ssot`.
1. Verify the naming check passes under the narrowed scope.
1. Re-run the surrounding policy tests to ensure no other steps regress.
