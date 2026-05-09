# Delta: Proof Baseline

## ADDED Requirements

### Requirement: Kernel Convergence Slices Use Blocking Changed-Scope Proof

Kernel convergence slices MUST run changed-scope blocking proof for encoding, markdown, package
deployment, package metadata, and governed residue before broader structural folding continues.

#### Scenario: changed-scope residue fails before the slice expands

- GIVEN a selected kernel-convergence slice touches governed encoding, markdown, deployment, or
  package-metadata surfaces
- WHEN the slice proof closure runs
- THEN those changed-scope checks MUST fail the slice before broader convergence continues
- AND maintainers MUST resolve the residue instead of postponing it to a subsequent mixed batch

#### Scenario: structural package fold waits for supporting proof surfaces

- GIVEN a package-convergence slice depends on package metadata, deployment, or residue checks
- WHEN those supporting proof surfaces are not yet green for the changed scope
- THEN the structural fold MUST stop
- AND the supporting proof surfaces MUST be repaired before the fold is treated as ready
