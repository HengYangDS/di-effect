---
Status: stable
Date: 2026-04-14
---

# Ecosystem Plan (Monorepo + Extensions)

- **Document Series**: 00 Planning (Part 1/4)
- **Previous**: -
- **Next**: [Ecosystem Fragment Ledger](eco-027-ecosystem-fragment-ledger.md)
- **Reading Time**: 35 minutes
- **Last Updated**: 2026-03-24
- **Status**: Archived
- **Status Notes**: All stages (0-6) complete. 31 packages delivered. Now in Run Mode.
- **Version**: 0.11
- **Decision Date**: 2026-01-25
- **Scope**: Monorepo structure, core scope, stdlib scope, extension panorama
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../../README.md)

## Section Index

This document is split into focused sections:

- [Executive Summary](eco-006-executive-summary.md)
- [Goals](eco-027-ecosystem-fragment-ledger.md#goals)
- [Non-goals](eco-027-ecosystem-fragment-ledger.md#non-goals)
- [Design SSOT Alignment](eco-027-ecosystem-fragment-ledger.md#design-ssot-alignment)
- [Core Architecture Overview][ref-1]
- [Core Scope (di-effect-core)][ref-2]
- [Core Dependency Policy](eco-011-core-dependency-policy.md)
- [Stdlib Scope (di-effect-stdlib)][ref-3]
- [Extension Panorama (Full Ecosystem)][ref-4]
- [Observability Package Detail][ref-5]
- [Testing Package Detail][ref-6]
- [Functional and Data Package Detail][ref-7]
- [Monorepo Layout](eco-027-ecosystem-fragment-ledger.md#monorepo-layout)
- [Versioning and Release][ref-8]
- [Migration guidance](eco-027-ecosystem-fragment-ledger.md#migration-guidance)
- [Risk Register](eco-027-ecosystem-fragment-ledger.md#risk-register)
- [Expert Committee Review (Summary)][ref-9]
- [Multi-Agent Coordination Roadmap][ref-10]
- [Open Decisions](eco-027-ecosystem-fragment-ledger.md#open-decisions)
- [Next Actions](eco-025-next-actions.md)
- [Execution Roadmap (Stages 0-5)][ref-11]

For cross-links and navigation, use the section index above.

[ref-1]: eco-027-ecosystem-fragment-ledger.md#core-architecture-overview
[ref-10]: eco-023-multi-agent-coordination-roadmap.md
[ref-11]: eco-027-ecosystem-fragment-ledger.md#execution-roadmap-stages-0-5
[ref-2]: eco-012-core-scope-di-effect-core.md
[ref-3]: eco-013-stdlib-scope-di-effect-stdlib.md
[ref-4]: eco-014-extension-panorama-full-ecosystem.md
[ref-5]: eco-027-ecosystem-fragment-ledger.md#observability-package-detail
[ref-6]: eco-027-ecosystem-fragment-ledger.md#testing-package-detail
[ref-7]: eco-027-ecosystem-fragment-ledger.md#functional-and-data-package-detail
[ref-8]: eco-027-ecosystem-fragment-ledger.md#versioning-and-release
[ref-9]: eco-022-expert-committee-review-summary.md
