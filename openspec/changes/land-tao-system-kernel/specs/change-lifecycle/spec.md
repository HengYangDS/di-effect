# Delta: Change Lifecycle

## ADDED Requirements

### Requirement: Program-Level Kernel Convergence Changes Stay Slice-Bound

Oversized cross-package kernel convergence work MUST bind to one active program-level change and
MUST close through semantically detached slices rather than one mixed mega-batch.

#### Scenario: program-level change binds oversized convergence work

- GIVEN a worktree carries architecture, runtime, package, docs, and proof-surface edits that
  exceed one narrow change
- WHEN maintainers continue implementation on that branch
- THEN the branch MUST declare one active program-level change that explains the broader
  convergence program
- AND the branch MUST NOT rely only on unrelated narrow active changes to justify the wider scope

#### Scenario: detached closeout batch stays semantic and proofable

- GIVEN a program-level kernel convergence branch contains multiple semantic slices
- WHEN maintainers prepare one closeout batch
- THEN the selected batch MUST map to one dominant semantic center
- AND it MUST have one explicit proof closure
- AND unrelated remaining slices MUST stay out of that batch
