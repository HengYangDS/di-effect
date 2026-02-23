# OpenSPEC Governance

## Status

Accepted

---

## Context

- The repo already has SSOT ADRs under `docs/ssot/adr/` and a spec delta gate in
  `scripts/checks/check_spec_deltas.py`.
- Repo-level `specs/`, `decisions/`, and `changes/` exist but require project-specific guidance.
- We need a lightweight, repo-first process that aligns with SSOT and avoids duplication.

---

## Decision

- Adopt OpenSPEC as the repo-local governance layer that lives in `specs/`, `decisions/`, and
  `changes/`.
- Use `specs/` for non-trivial behavior/API contracts and `decisions/` for durable choices.
- Use `changes/` for implementation deltas and risk/validation summaries.
- SSOT/ADR remain authoritative; OpenSPEC documents must reference SSOT/ADR instead of duplicating
  them.
- Promote any decision that changes architecture boundaries or conflicts with SSOT into an ADR and
  update SSOT as needed.

---

## Consequences

- Code changes are expected to include a spec delta, aligned with the spec-delta check.
- OpenSPEC provides a lightweight pre-ADR path without fragmenting SSOT.
- Additional review overhead is required, but scope is explicit and MECE.
