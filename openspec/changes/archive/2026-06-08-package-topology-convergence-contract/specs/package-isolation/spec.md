## MODIFIED Requirements

### Requirement: Package Topology Convergence Uses Core Grammar

Package topology convergence MUST use the active physical package role matrix and DI-Effect kernel
grammar before adding packages, moving modules, splitting assemblies, merging assemblies, or
claiming that a package owns terminal runtime behavior. Proposed package topology changes MUST be
expressible as machine-checkable convergence records before files move.

#### Scenario: package topology convergence record validates move gates

- GIVEN maintainers propose to move, split, merge, or delete package modules
- WHEN the proposal is represented as a package topology convergence record
- THEN the record MUST name subject id, current package, target package, semantic owner, contract or
  IR owner, import-boundary update, package metadata update, proof command, and deletion target
- AND runtime behavior records MUST name effect boundary, injected `Clock`, injected `EventBus`,
  evidence boundary, and Chronicle boundary
- AND the record MUST reject forwarding shells, alias packages, compatibility wrappers, and
  technology-family staging packages as steady-state residue
