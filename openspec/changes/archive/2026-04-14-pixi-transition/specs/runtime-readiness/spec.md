# Spec: Pixi Transition for Runtime Readiness

---

## Subject: host-env-substrate

---

## ADDED Requirements

### Requirement: REQ-PIXI-001

The system MUST identify the Pixi substrate.

#### Scenario: verify-pixi-substrate

- When the project root contains `pixi.toml`.
- Then `di-effect env doctor` MUST recognize Pixi as a valid manager.
- And `just` tasks MUST delegate to `pixi run`.

### Requirement: REQ-PIXI-002

The system MUST support environment fallback.

#### Scenario: fallback-to-conda

- When `pixi` is not installed on the host.
- Then the environment management logic MUST fall back to `micromamba` or `conda` as specified in the contract.
