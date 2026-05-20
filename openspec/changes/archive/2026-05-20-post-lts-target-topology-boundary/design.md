# Design: Post-LTS Target Topology Boundary

---

## Context

The active Python 3.12 epoch removes the old LTS blocker. Existing target truth lives in
`di_effect_data.platform.target_architecture`, which selects the quant platform target and role
membranes while explicitly claiming `target-contract-only` support. Before this 2026-05-20 change,
execution capsule continuation pointed to post-LTS topology work without exposing a structured
boundary record.

---

## Decisions

- Own target-topology facts in `di-effect-data`, next to the existing target architecture contract.
  Tooling may project the result, but it must not become a second source of topology truth.
- Keep the new payload read-only and fail-closed. It can report a defined boundary, but activation
  stays blocked until Rust runtime parity, provider execution proof, and target backend proof gates
  exist.
- Project only bounded fields into the execution capsule: activation status, support claim,
  unsupported runtime claims, blocker count, role membrane count, evidence refs, and next action.
- Preserve current package direction. `di-effect-tooling` may depend on `di-effect-data`; governance
  does not import data-platform implementation.

---

## Rejected Options

- **Implement provider/backend execution now**: rejected because the repository has target contracts
  and planning evidence, not adapter proof or runtime lowering evidence.
- **Encode the boundary only in docs**: rejected because the capsule must give agents a compact,
  machine-readable continuation surface.
- **Create a new capability**: rejected because runtime readiness, data-platform, and agent surface
  contracts already own the relevant invariants.

---

## Proof Strategy

- Unit tests for the data-platform boundary payload and invalid target contract handling.
- Unit tests for capsule projection and next-action fields.
- OpenSpec strict validation, focused test runs, and promotion readiness proof before closeout.
