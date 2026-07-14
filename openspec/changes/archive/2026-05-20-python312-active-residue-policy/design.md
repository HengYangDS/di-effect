# Design: Python 3.12 Active Residue Policy

---

## Decision

Use the existing residue-boundary gate as the epoch-residue authority:

- active docs are added to the scan target set;
- pre-floor Python, runtime-floor, and version-suffixed optional Pydantic support markers are
  first-class residue markers;
- generic forwarding/alias/compat markers keep their current package/test/githook behavior;
- active documentation receives only the targeted epoch-residue markers to avoid broad prose false
  positives.

This keeps one policy authority and avoids a new command, wrapper, or second scanner.

---

## Rationale

The repeated strict-push返工 pattern comes from stale authority surfaces surviving outside the
machine-checked path. Code, package metadata, and readiness were already converged to Python 3.12,
but accepted ADRs and usage guides could still tell agents to reason from pre-floor Python or
version-suffixed optional Pydantic.

The right fix is not another cleanup note. The active surfaces that agents read must be inside the
same proof gate that strict push already runs.

---

## Boundaries

- Archived OpenSpec changes and release notes are not rewritten by this policy.
- Test fixtures are allowed to mention retired markers when they are proving the gate itself.
- Active docs may still discuss historical decisions, but they must not state retired support
  windows or version-suffixed optional Pydantic as current guidance.

---

## Proof Strategy

- Unit tests prove the new active epoch markers fail.
- Unit tests prove active docs suppress unrelated generic prose noise while still failing epoch
  residue.
- Full-scope residue proof verifies the cleaned active repository surfaces.
- OpenSpec validation proves the contract is captured before archive.
