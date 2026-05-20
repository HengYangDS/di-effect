# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Post-LTS Transition Pack Selection Is Machine-Readable

The global agent continuation surfaces MUST select one deterministic post-LTS design-prep pack
candidate while preserving deferred status, prerequisites, and evidence refs as bounded
machine-readable fields.

#### Scenario: deferred pack ledger ranks transition candidates

- GIVEN design-prep contains only deferred post-LTS entries
- WHEN the deferred pack ledger groups retained paths
- THEN each pack row MUST include a deterministic transition rank, transition candidate id,
  suggested task branch, prerequisites, and evidence refs
- AND exactly one available pack MUST be exposed as the recommended transition candidate
- AND the ledger MUST NOT claim current-LTS support or mutate the retained design-prep worktree

#### Scenario: execution capsule selects the recommended post-LTS pack

- GIVEN governance and capability current-LTS slices have landed
- AND design-prep has no current-LTS actionable entries
- AND the deferred pack ledger exposes a recommended transition candidate
- WHEN the global execution capsule selects the next action
- THEN `next_action.kind` MUST identify a governed Python 3.12 epoch transition
- AND the next action MUST include the selected pack id, transition candidate id, suggested task
  branch, prerequisites, and evidence refs
- AND the capsule summary MUST stay compact without embedding retained design-prep history

#### Scenario: Python 3.12 epoch readiness carries the same candidate

- GIVEN Python 3.12 epoch readiness consumes the deferred pack ledger
- WHEN deferred post-LTS packs remain
- THEN epoch readiness MUST expose the same recommended pack id, transition candidate id, and
  suggested task branch
- AND it MUST keep provider execution, target backend execution, and Rust hot-path runtime support
  deferred until owner proof lanes close
