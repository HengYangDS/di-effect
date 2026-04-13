# Delta for taxonomy-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Proposal Subject And Reuse Kernel Stays Explicit

The repository OpenSpec taxonomy MUST require every active proposal capability bullet to declare a
stable `subject=` and an explicit `reuse=` decision so ownership and compaction intent stay
frontloaded before implementation.

#### Scenario: active proposal declares subject and reuse metadata

- GIVEN a contributor authors an active proposal capability bullet
- WHEN repo-local proposal validation or workflow preflight evaluates that bullet
- THEN the bullet MUST include nonblank `subject=` metadata
- AND the bullet MUST include `reuse=` metadata with one of `reuse`, `extend`, `extract`, or `new`

#### Scenario: one active subject stays single-owner and single-change

- GIVEN active proposals exist in the current workspace
- WHEN routing governance evaluates normalized subject metadata
- THEN one active subject MUST NOT resolve to multiple owner surfaces inside one active change
- AND the same active subject MUST NOT appear in multiple active changes at the same time
