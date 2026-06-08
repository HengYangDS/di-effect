---
Status: stable
Date: 2026-06-09
---

# Decisions

- **Last Updated**: 2026-06-09
- **Status**: Active
- **Reference map**: [ADR Index](adr/adr-index.md), [DEC Index](dec/dec-index.md)

This directory is the documentation decision zone. It does not create a new authority layer; it
groups the two governed decision families so readers can discover durable decisions from one place.

| Family | Entry                                          | Owns                                                                                                        |
| ------ | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| ADR    | [Architecture Decision Records](adr/README.md) | Architecture, runtime, package ontology, and durable structural invariants.                                 |
| DEC    | [Tooling and Process Decisions](dec/README.md) | Tooling, collaboration, projection, command-plane, and operating-process choices after architecture stands. |

Use the smallest authoritative surface that matches the question:

1. Use OpenSpec when changing live behavior, contracts, acceptance semantics, or change closure.
1. Use ADR when changing kernel invariants, architecture boundaries, package ontology, or runtime
   truth.
1. Use DEC when architecture stands but tooling, collaboration, projection, or operational policy
   needs a durable ruling.
1. Use a guide or runbook when no new durable decision is required.

Generated cross-family review views remain under [`docs/_generated/`](../_generated/):

- [Decision Knowledge Graph](../_generated/decision-graph.md)
- [Decision Changelog](../_generated/decision-changelog.md)
- [Decision Coverage Matrix](../_generated/decision-coverage-matrix.md)
