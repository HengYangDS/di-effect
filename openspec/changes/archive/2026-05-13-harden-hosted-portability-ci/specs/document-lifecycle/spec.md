# Delta for Document Lifecycle

---

## ADDED Requirements

### Requirement: DocOS Registry Materialization Is Clock-Stable

DocOS registry materialization MUST keep generated registry outputs deterministic across
wall-clock-only changes, and MUST update generated freshness dates only when the registry content
itself changes.

#### Scenario: check mode ignores date-only clock drift

- GIVEN the tracked DocOS registry outputs already match the current document inventory
- AND the current wall-clock date differs from the existing generated registry date
- WHEN `di-effect docs sync registry --check` runs
- THEN the check MUST pass without rewriting the generated date fields
- AND hosted CI MUST NOT fail solely because local closeout and hosted policy ran on different dates

#### Scenario: content drift still updates freshness date

- GIVEN the document inventory, taxonomy, redirects, or registry records change
- WHEN maintainers regenerate the DocOS registry outputs
- THEN the generated registry date fields MAY update to the active run date
- AND the check mode MUST still report the registry outputs as out of date before regeneration
