# Design: docos-semantic-audit-automation-20260608

## Decision

Implement semantic audit as a derived report/check, not as a new lifecycle object.

The report pulls facts from existing owners:

1. Registry and catalog for document identity and existence.
1. Fact ledger and relation integrity for relation and canonical-subject findings.
1. Freshness runtime for archive-candidate and stale/missing-metadata findings.
1. Local duplicate scans for path and document-id uniqueness facts.

## Rationale

This keeps SSOT and DRY boundaries intact. The semantic audit does not own facts; it composes facts
for maintainers who need one progressive summary before deciding whether to repair, archive, or
promote documentation. The public surface lives under `docs check governance` because the command is
an evaluative governance check, while rendering stays in the existing DocOS reporting package.

## Boundaries

- The command may write an operator report under `var/reports/`.
- The command MUST fail only when an owned fact source reports actionable findings.
- The report MUST explicitly label itself as a derived view.
- Freshness rules MUST be reused from the existing freshness runtime.
- Temporal compose drift repair is limited to the policy-declared image tag and does not change
  DocOS semantics.
