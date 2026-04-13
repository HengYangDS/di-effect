# Proof Baseline Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Proof Lanes Retire Recurring Hygiene Residue

Tracked files touched by proof-baseline hooks MUST be stored in their canonical encoding,
formatting, docstring, and markdown-spacing state so repeated proof runs do not create avoidable
workspace drift.

#### Scenario: source gate rejects explicit non-canonical JSON escaping

- GIVEN a Python source under `packages/` or `scripts/` participates in proof-governed artifact
  generation, refresh, or policy enforcement
- WHEN the source passes explicit `ensure_ascii=False` to a JSON renderer
- THEN proof-baseline governance MUST fail the source before commit or policy execution
- AND maintainers MUST reuse canonical JSON escaping instead of relying on hook rewrites
