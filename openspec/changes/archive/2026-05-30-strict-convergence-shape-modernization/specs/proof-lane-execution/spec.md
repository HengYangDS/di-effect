## ADDED Requirements

### Requirement: Convergence Shape Governance Blocks Structural Residue

Policy proof lanes MUST treat convergence-shape as a strict structural residue gate once the live
residual set has been eliminated.

#### Scenario: policy catalog runs strict convergence-shape

- GIVEN current governed package, hook, and example surfaces have no convergence-shape residuals
- WHEN policy step assembly builds the governance convergence-shape step
- THEN the step MUST invoke `di-effect repo check governance convergence-shape --strict`
- AND it MUST NOT rely on a partial no-growth budget for individual legacy residue families

#### Scenario: strict convergence-shape rejects legacy data shells

- GIVEN governed Python code introduces a `NamedTuple` data holder, a bare `pass` residue, copied
  command-surface CLI options, or local shape-normalizer helpers
- WHEN `di-effect repo check governance convergence-shape --strict` evaluates the repository
- THEN the check MUST report the structural residue before closeout
- AND the repair MUST reuse canonical frozen value objects or existing owner helpers rather than
  adding compatibility shells
