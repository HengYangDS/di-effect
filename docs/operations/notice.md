---
Status: stable
Date: 2026-04-14
---

# SSOT Notice

- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [Docs Index](../README.md)

This notice owns the active docs-governance check map for SSOT-labeled documentation maintenance.
Architecture and policy facts remain owned by Tao, OpenSpec, ADR/DEC records, package sources, and
tracked policy/config registries.

## Maintenance

This maintenance notice is tracked in this repository. Use
[RUN-01](../guides/reference/runbook-registry.md#policy--quality-gates) in
[Runbook Registry](../guides/reference/runbook-registry.md) for the full gate set. Direct checks and
SSOT tooling are registered as:

- SSOT-01: doc anchors
- SSOT-02: doc naming
- SSOT-03: doc registry
- SSOT-04: Mermaid label lint
- SSOT-05: superseded ADR references
- SSOT-06: version history lint
- SSOT-07: language-boundary scan
- SSOT-09: doc count check (drop `--check` to update)
- SSOT-11: policy registry lint
- SSOT-13: TypeVar import gate
- SSOT-14: portability import gate
- SSOT-15: assembly dependency gate
- SSOT-16: internal import gate
- SSOT-17: BOM check
- SSOT-18: Markdown line-break lint
- SSOT-19: Markdown format lint
- SSOT-20: non-canonical artifact path lint
- SSOT-22: ADR metadata consistency
- SSOT-22A: ADR/code bidirectional link lint
- SSOT-23: root artifact guard
- SSOT-24: tools state guard
- SSOT-25: markdown structure lint
- SSOT-26: SSOT metadata lint
- SSOT-27: var layout lint
- SSOT-29: IDE settings sync check

SSOT-26 expects a parser-stable metadata block immediately after each governed SSOT H1:

- one contiguous run of top-level single-line `- **Key**:` bullets
- required keys: `Status`, `Last Updated`/`Date`, and `Reference map`
- no intro paragraph or indented continuation lines before the block ends

Full authoring contract: [Document Metadata](../../rules/guidelines/metadata/document-metadata.md).

Policy-aligned naming governance also runs through `di-effect repo check governance semantic-naming`
([`semantic.py`][implementation-semantic-implementation]), which blocks unregistered series
prefixes, unstable status tokens, and opaque naming shells from becoming new repo defaults while
also rejecting stale or incomplete historical naming exceptions.

[implementation-semantic-implementation]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/naming/semantic.py
