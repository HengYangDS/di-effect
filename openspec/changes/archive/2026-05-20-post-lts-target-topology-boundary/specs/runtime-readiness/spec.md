# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Post-LTS Target Topology Boundary Fails Closed

Post-LTS target topology readiness MUST expose a machine-readable boundary after Python 3.12 epoch
activation without treating target architecture evidence as provider, Rust, or target backend
execution support.

#### Scenario: active Python 3.12 epoch still blocks target topology activation

- GIVEN the Python 3.12 epoch state is `active`
- AND the quant target architecture contract validates
- WHEN post-LTS target topology readiness is emitted
- THEN the boundary status MUST be defined
- AND target topology activation MUST remain blocked
- AND Rust hot-path runtime, provider execution, provider persistence, network IO, and target
  backend execution claims MUST be false
- AND blockers MUST include Rust boundary parity, provider execution proof, and target backend
  execution proof gates

#### Scenario: invalid target contract blocks earlier than runtime promotion

- GIVEN the selected target architecture fails validation
- WHEN post-LTS target topology readiness is emitted
- THEN the boundary status MUST be invalid
- AND activation MUST remain blocked
- AND validation issues MUST be included as evidence-bearing blockers
