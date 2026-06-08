# Design: docos-semantic-audit-20260608

## Decision

Use a research dossier for the first full semantic audit snapshot.

## Rationale

The audit is evidence gathered from existing checks: registry validation, relation integrity,
freshness, archive queue, uniqueness, and fact-ledger summary. A dossier keeps the snapshot
discoverable without making it a current authority surface. If the audit becomes repeatable and
useful, a subsequent phase can promote it into a generated report or policy gate.

## Boundaries

- The registry remains the source of document identity.
- The fact ledger remains the generated projection of registry truth.
- The dossier records conclusions and promotion candidates; it does not own cleanup rules.
