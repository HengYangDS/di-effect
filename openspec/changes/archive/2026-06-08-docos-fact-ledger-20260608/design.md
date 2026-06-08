# Design: docos-fact-ledger-20260608

## Decision

Generate `docs/_meta/fact_ledger.json` from the DocOS registry alongside catalog and agent manifest
artifacts.

## Rationale

The fact ledger is a projection of existing registry truth. It belongs with generated metadata, not
inside authored narrative docs, because this execution batch needs a stable machine input for
cleanup phases. The ledger contains candidate issues rather than enforcement decisions so the
governance checks can remain separate and more precise.

## Boundaries

- The registry remains the source of truth for document identity and authored relation metadata.
- The ledger may report missing documents, broken relation targets, and duplicate canonical subjects
  as candidates.
- Cleanup phases in this execution batch may consume the ledger, but they must not edit it by hand.

## Alternatives Rejected

- A Markdown-only audit report: rejected because this execution batch needs structured input.
- A separate authored relation registry: rejected because it would split authority from
  `docs/_meta/registry.toml`.
