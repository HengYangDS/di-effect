# Design: terminal-architecture-landing

---

## Boundary

This change turns the terminal blueprint into a small package-owned contract. It intentionally does
not execute or install the selected frameworks. The contract is target evidence, not activation.

The owner surface is `di_effect_tooling.repo.architecture.runtime.terminal_contract` because the
contract spans both rails. Data-platform target details remain owned by
`di_effect_data.platform.target_architecture`; the terminal contract references those owner refs
instead of replacing them.

---

## Decisions

- Represent terminal IR families as explicit records with rail, ownership, allowed backends, and
  forbidden ownership.
- Represent selected frameworks as role membranes with domain, owner package, owner ref, role kind,
  support status, canonical inputs, runtime outputs, proof obligations, fallback, warm alternate,
  cold exit, forbidden ownership, deletion test, token note, and performance note.
- Keep first membrane support status as `target-design`. A future `current-lts` promotion must name
  promotion evidence refs.
- Keep overclaim detection bounded and reusable. This change adds the detector and tests; command
  wiring can follow once the contract proves stable.

---

## Rejected Options

- **Put Pants and Dagger in `di-effect-data`**: rejected because they are system-rail proof and
  delivery mechanisms, not data-platform topology.
- **Create a flat provider registry**: rejected because provider mechanisms have different owners
  and roles. The contract uses role membranes, domains, and owner refs instead.
- **Promote selected frameworks as current support**: rejected because no execution proofs,
  promotion evidence, or deletion drills exist for these terminal roles yet.

---

## Proof Strategy

- Unit tests prove the default contract includes required IR families and selected membranes.
- Negative tests prove current support requires promotion evidence and missing IR families are
  rejected.
- Overclaim tests prove current-support language is rejected unless target-design qualifiers are
  present.
- OpenSpec validation proves live spec deltas cover the code change.
