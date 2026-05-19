# kernel Spec Delta

## ADDED Requirements

### Requirement: Tao Convergence Projection Preserves Four Anchors

Global convergence projections MUST preserve Tao, Subject, Transition, and Chronicle as the only
kernel anchors while treating DI, Effect, OpenSpec, capability packs, gates, capsules, and proofs as
derived grammar.

#### Scenario: DI and Effect remain derived grammar

- GIVEN a global execution capsule reports repository convergence posture
- WHEN it describes DI, Effect, OpenSpec, capability packs, or gates
- THEN the payload MUST keep the Tao anchor set limited to Tao, Subject, Transition, and Chronicle
- AND DI and Effect MUST be described as derived grammar for subject assembly and transition
  semantics rather than as new anchors

#### Scenario: convergence chain stays executable

- GIVEN a Tao convergence projection is emitted
- WHEN an agent reads the chain model
- THEN it MUST expose
  `tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`
- AND each projected continuation row MUST classify itself under that chain instead of introducing a
  parallel lifecycle authority
