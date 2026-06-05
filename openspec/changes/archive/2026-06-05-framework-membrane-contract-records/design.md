# Design: framework-membrane-contract-records

---

## Boundary

This change moves the framework-admission record shape into `di-effect-contracts`. It does not move
terminal framework selections, data-platform topology details, provider execution, or framework
configuration into a new registry.

The canonical type is `FrameworkRoleMembrane`. Terminal architecture remains responsible for the
first selected framework rows. The shared contract owns field shape, support-status vocabulary, role
kind vocabulary, JSON projection, and validation.

---

## Decisions

- Use `attrs` immutable records to match existing repo contract surfaces.
- Keep normalization pure and local to the framework membrane module.
- Keep support statuses as contract constants: `current-lts`, `target-design`, and
  `deferred-post-lts`.
- Keep role kinds close to the terminal architecture vocabulary: provider, effect handler, compiler
  target, projection shell, proof tool, and front end.
- Let terminal contract pass its required membrane ids into the shared validator so terminal
  coverage stays local without duplicating validation logic.
- Do not preserve `TerminalRoleMembrane` as an alias shell. Callers must import the canonical shared
  type.

---

## Rejected Options

- **Leave the type in tooling**: rejected because framework membrane records are shared contracts,
  not tooling-only implementation details.
- **Migrate every role membrane in the repo now**: rejected because data-platform target topology
  has separate ownership and should move in a focused follow-up slice.
- **Create a generated framework registry**: rejected because the contract record must land before
  registry generation is useful or safe.

---

## Proof Strategy

- Unit tests prove shared membrane projection, required-field validation, invalid role/status
  rejection, and current-support promotion evidence gating.
- Existing terminal contract tests prove terminal architecture consumes the shared contract and
  keeps target-design posture.
- OpenSpec validation and repo-local checks prove capability routing and lifecycle closure.
