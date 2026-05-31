# Guidelines Index

Physical index for the split content behind [Development Guidelines](../guidelines.md). The
entrypoint owns activation order; this directory owns placement clarity.

---

## Contract

| Field     | Resolution                                                                                                                                                                                                 |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../guidelines.md), [Rules System](../README.md), [Tao source text](../../system/tao.md), and [agent guide contract policy](../../.config/tooling/repo/agent_guide_contract.toml). |
| Trigger   | A maintainer needs to place, move, or load a guideline document.                                                                                                                                           |
| Action    | Keep each document in exactly one taxonomy role and derive bundle order from the tracked policy.                                                                                                           |
| Evidence  | `di-effect control-plane check guide`, `di-effect docs bundle-guidelines --check`, and docs fast checks.                                                                                                   |
| Stop      | Duplicate entrypoints, catch-all decision pages, unclassified guideline files, or reference text becoming policy truth.                                                                                    |

---

## Contents

<!-- DOC-AUTO: guideline_index -->

- **Decision**

  - [Scope and Boundary](decision/scope-boundary.md)
  - [Quick Reference](decision/quick-reference.md)
  - [Decision Lookup](decision/decision-lookup.md)
  - [Implementation Reference](decision/implementation-reference.md)
  - [Context and Rationale](decision/context-rationale.md)
  - [Advanced Topics](decision/advanced-topics.md)
  - [Quality Assurance](decision/quality-assurance.md)

- **Metadata**

  - [Document Metadata](metadata/document-metadata.md)

- **Reference**

  - [Python Portability Matrix](reference/python-portability-matrix.md)
  - [Artifact Paths](reference/artifact-paths.md)
  - [Operational Flags and Commands](reference/operational-flags-and-commands.md)
  - [SSOT Reference Map](reference/ssot-reference-map.md)
  - [Project Example Snippets](reference/project-example-snippets.md)
  - [Full Decision Matrix Reference](reference/full-decision-matrix-reference.md)
  - [Glossary](reference/glossary.md)

<!-- /DOC-AUTO -->

---

## Directory Rules

- [Development Guidelines](../guidelines.md) is the only guidelines entrypoint.
- [Guidelines Index](README.md) and [Reference Index](reference/README.md) are indexes, not rule
  owners.
- Decision pages must stay MECE and below the configured line limit.
- Reference pages must contain the `reference-only` role in their `Contract` section.
- Bundle source order comes from [agent guide contract policy][policy-agent-guide-contract], not
  Python-only constants.

[policy-agent-guide-contract]: ../../.config/tooling/repo/agent_guide_contract.toml
