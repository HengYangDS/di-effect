# Delta for ir-governance

---

## ADDED Requirements

### Requirement: Terminal Contract Validation Is Executable

Terminal architecture governance MUST provide an executable check for terminal contract records,
bounded agent capsule synchronization, and target-framework overclaim language in active terminal
architecture docs. The check MUST reuse the terminal architecture contract and capsule projection
instead of creating a second registry or prose-only review path.

#### Scenario: terminal contract check validates contract and capsule

- GIVEN a maintainer runs `di-effect repo check governance terminal-contract`
- WHEN the terminal architecture contract and agent capsule are valid
- THEN the check MUST pass without requiring provider execution, backend activation, or generated
  capsule truth
- AND validation MUST fail when the terminal contract, capsule support claim, terminal flow, or
  capsule row counts drift

#### Scenario: terminal contract check rejects framework overclaim wording

- GIVEN active terminal architecture docs mention a target-design framework membrane such as Pants,
  Dagger, Zarr, Ibis, DataFusion, DolphinDB, or Rust
- WHEN the text describes that framework with current-support wording without an explicit
  target-design or not-current qualifier
- THEN the terminal contract check MUST report an issue
- AND the check MUST NOT require the framework to be installed or imported
