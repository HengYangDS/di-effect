# Delta for architecture-modeling

---

## ADDED Requirements

### Requirement: Terminal Architecture Blueprint Is Compact Authority

The architecture model MUST treat the canonical terminal architecture blueprint as the compact
current-vs-target authority for repo-wide architecture decisions. The expanded dual-rail terminal
blueprint remains the detailed rationale and extraction corpus absorption reference, but future
architecture slices MUST start from the compact authority before adding framework, package topology,
runtime substrate, data platform, native hot-path, or agentic-surface work.

#### Scenario: terminal architecture decisions start from compact authority

- GIVEN maintainers or agents plan repo-wide architecture work
- WHEN the work affects framework admission, IR taxonomy, DI-Effect style convergence, package
  topology, dual-rail scope, data-platform target, hot-path carrier selection, or agentic surfaces
- THEN the plan MUST reference the compact terminal architecture blueprint as the first authority
- AND it MAY reference the expanded dual-rail terminal blueprint for rationale and absorption detail

#### Scenario: target design remains separate from current support

- GIVEN the compact terminal architecture blueprint selects a target framework, runtime, carrier,
  package role, or data-platform capability
- WHEN docs, specs, CLI output, or implementation plans describe current repository support
- THEN they MUST distinguish current implementation, active program, target architecture, extraction corpus
  evidence, and inference
- AND target architecture selections MUST NOT be presented as implemented support until tracked
  code, proof, evidence, and closeout exist

#### Scenario: extraction corpus absorption does not resurrect retired worktrees

- GIVEN a future change uses archived extraction evidence terminal material
- WHEN that material enters current repository authority
- THEN it MUST enter through a named OpenSpec change, code or docs update, proof evidence, and local
  closeout
- AND maintainers MUST NOT bulk merge, resurrect, or recreate the retired extraction corpus branch or
  worktree as an implementation source
