# Design

## Read Model

The report and trace commands are read-only projections over existing decision sources:

- primary ADR/DEC records parsed by the decision-artifact runtime;
- family contract rows loaded from `docs/_meta/decision_families.toml`;
- generated-artifact plans produced by the same refresh/check mechanism;
- graph edges derived from primary records and implementation-link registries;
- governance documents and gate commands defined by the operating model.

The commands intentionally do not parse `docs/_generated/decision-graph.md`; rendered Markdown is a
generated artifact, not an API. The graph runtime exposes edge derivation as a reusable public
helper so generated artifacts and command reports share the same source of truth.

The decision-family registry is the machine source for family roots, template paths, generated
artifact placement, body metadata order, authority terms, forbidden fields, and cross-family
reference roles. Static Python constants remain only as a compatibility projection over the tracked
registry. The generated decision-record manifest combines the family registry with primary record
frontmatter so tools can consume decision state without scraping Markdown tables.

## Command Semantics

`di-effect docs decision report` emits a structured closeout report. It exits nonzero when generated
decision artifacts are stale or artifact planning reports findings. It does not run every quality
gate itself; it lists the required gate bundle so closeout can combine the readiness report with the
existing authoritative checks.

`di-effect docs decision trace` emits a structured filtered edge report. It accepts filters for
record, package bucket, process-surface bucket, edge type, target substring, and display limit.
Empty matches fail because a closeout trace sample that proves nothing is an actionable review
failure.

## Boundaries

The implementation does not add new authority files, family-local report directories, or mutable
quality-check subcommands. ADR and DEC retain one shared lifecycle mechanism while preserving
separate architecture and process/tooling authority.

`docs/_meta/decision_record_manifest.json` is generated, but it lives under the tracked metadata
surface because it is a reviewable decision contract. Disposable generated JSON remains ignored by
default.
