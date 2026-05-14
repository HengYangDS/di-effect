# Operationalize Decision Record Reports

## Why

ADR and DEC governance already validates record shape, ledgers, implementation links, generated
artifacts, and family symmetry, but closeout still requires a reviewer to synthesize readiness from
several commands and manually inspect the generated graph. The family contract also still has too
much static code authority for roots, metadata order, authority terms, and artifact placement. That
leaves the system correct but less operable than the decision-record model requires.

## What Changes

- Add a read-only ADR/DEC closeout report on the canonical decision command surface.
- Add a read-only graph trace command that filters derived graph edges by record, package, process
  surface, edge type, or target substring.
- Move ADR/DEC family contract values into `docs/_meta/decision_families.toml`.
- Generate and track `docs/_meta/decision_record_manifest.json` as the machine projection for family
  and primary-record state.
- Reuse generated-artifact planning and graph-edge derivation instead of parsing rendered Markdown.
- Document the commands in the operating model, ADR/DEC family READMEs, audit, closeout plan, and
  live document-lifecycle spec.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-operational-reports; reuse=extend; change=ADR/DEC
  governance MUST expose tracked family contracts, a generated machine manifest, and read-only
  closeout and trace reports from canonical records and derived graph edges;
  facet:lifecycle=closeout,traceability; facet:surface=docs,cli; facet:consumer=agent,human,tool;
  facet:authority=repo-local

## Impact

- Operators can close local decision-record work from one readiness report plus targeted graph
  samples.
- Decision graph review no longer depends on manual Markdown table inspection.
- Tools can consume a generated manifest instead of scraping README/index/graph Markdown.
- Generated ADR/DEC artifacts remain derived and unchanged unless an explicit refresh command runs.
