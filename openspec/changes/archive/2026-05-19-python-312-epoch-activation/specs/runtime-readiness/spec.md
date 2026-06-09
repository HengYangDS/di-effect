# runtime-readiness Spec Delta

## ADDED Requirements

### Requirement: Runtime Readiness Separates Current LTS From Future Runtime Activation

Runtime readiness MUST expose future runtime activation gates as machine-readable blockers before
the repository claims those runtimes as current support.

#### Scenario: Python 3.12 epoch readiness reports floor blockers

- GIVEN the root project already declares Python 3.12 as the local command-plane default
- AND package `requires-python` floors still include runtime floor runtimes
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report an `activation-required` state
- AND it MUST include package floor blockers with package-count evidence
- AND it MUST NOT claim that the package runtime support line has already switched to Python 3.12

#### Scenario: Python 3.12 epoch readiness reports compatibility retirement blockers

- GIVEN `packages/removed runtime package` or `.config/tooling/repo/runtime-floor-policy.toml` still exists
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report a compatibility-boundary blocker
- AND it MUST name the forwarding package and policy refs that must be retired in the epoch
  switch

#### Scenario: Python 3.12 epoch readiness is read-only unless explicitly recorded

- GIVEN an operator runs `di-effect repo epoch python312-readiness --output json`
- WHEN the command builds the readiness payload
- THEN it MUST inspect repository facts without mutating worktrees, branches, OpenSpec, providers,
  or extraction corpus
- AND it MUST write a coordination artifact only when `--record` is explicitly supplied

#### Scenario: Python 3.12 epoch readiness reads shared extraction corpus artifacts from task worktrees

- GIVEN an operator runs Python 3.12 epoch readiness from a linked task worktree
- AND the primary checkout contains the extraction corpus queued-pack coordination artifact
- WHEN the command builds the readiness payload
- THEN it MUST inspect package floor facts from the requested checkout root
- AND it MUST read extraction corpus queued-pack facts from the primary checkout artifact root
- AND it MUST NOT require copying extraction corpus artifacts into the task worktree
