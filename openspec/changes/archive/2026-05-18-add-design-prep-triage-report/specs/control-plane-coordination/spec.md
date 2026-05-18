# control-plane-coordination Delta

## ADDED Requirements

### Requirement: Design-Prep Triage Report Buckets Remaining Work

The design-prep coordination tooling MUST expose a compact, read-only triage report that groups
retained terminal entries by semantic follow-up category and recommended next action.

#### Scenario: open terminal entries are grouped without mutating quarry state

- GIVEN retained design-prep terminal entries remain open
- WHEN `di-effect repo task-branch design-prep-triage` builds a report
- THEN the report MUST group entries by semantic category, disposition group, and top-level path
- AND each bucket MUST include a bounded path preview and recommended next action
- AND the command MUST NOT mutate the retained design-prep worktree, branches, or OpenSpec state

#### Scenario: closed entries are excluded by default

- GIVEN retained design-prep terminal entries include closed absorbed or rejected material
- WHEN the triage report runs without `--include-closed`
- THEN closed entries MUST be excluded from the report
- AND `--include-closed` MAY include them for audit use
