# Design: Guideline Reference Contract Hardening

---

## Context

The existing guideline system is already mostly compact:

- `.config/tooling/repo/agent_guide_contract.toml` owns route steps, taxonomy rows, line limits, and
  bundle order.
- [Development Guidelines](../../../../rules/guidelines.md),
  [Guidelines Index](../../../../rules/guidelines/README.md), and
  [Appendices](../../../../rules/guidelines/appendices/README.md) project bounded DOC-AUTO blocks
  from that owner.
- `di-effect control-plane check guide` validates taxonomy membership and route target categories.

The remaining gaps are enforcement precision, not missing prose.

---

## Decision

Extend the existing guide contract path:

1. Keep `agent_guide_contract.toml` as the only policy owner.
1. Harden the policy loader so each route step has at least one path.
1. Harden rule-contract validation so `reference-only` for reference appendices is required in the
   `Contract` section, where the contract claims it lives.
1. Fix the stale appendix anchor by routing the row to the existing owner section instead of adding
   a new heading.

---

## Alternatives Rejected

- Add a new guideline appendix or rules registry: rejected because the subject already has a TOML
  owner and generated projections.
- Rely only on lychee local-anchor checks: rejected because the contract violation is semantic; the
  guide checker should reject malformed guideline contracts before closeout.
- Add a bespoke Markdown parser for the matrix: rejected because existing section and marker helpers
  already cover the needed boundary.

---

## Proof Strategy

- Focused unit tests for route-step path-list validation and Contract-section marker enforcement.
- `di-effect control-plane check guide`
- `di-effect docs bundle-guidelines --check`
- `di-effect docs check fast` for changed guideline/OpenSpec Markdown.
- OpenSpec validate, archive, live-spec diff, skill gates, and changed-scope policy.
