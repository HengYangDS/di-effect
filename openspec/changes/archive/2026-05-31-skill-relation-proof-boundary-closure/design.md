# Design: skill-relation-proof-boundary-closure

## Boundary

The existing proof-strength predicate is the right owner. It already detects weak acceptance for
`composition_activation` and `conflict_resolution` cases by checking for primary authority wording
plus supporting/coactivation or conflict/exclusion wording. This change does not add a new proof
engine.

## Decision

Treat `proof_case_weak_relation_acceptance` as a failing proof finding in `skill-proof`. The
relation authority still lives in `.config/tooling/repo/skill_activation_contracts.toml`; the proof
ledger must state how each case proves that relation boundary.

## Consequences

- `./di-effect repo opportunity skill-proof --check --fail-on-findings` blocks future relation proof
  cases that omit the boundary they prove.
- `skill-scan` can still surface the same issue as a skill-portfolio opportunity, but closeout no
  longer depends on noticing an advisory opportunity.
- Existing proof cases need only small acceptance wording changes; no relation graph changes are
  needed.
