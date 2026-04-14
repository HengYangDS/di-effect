---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Non-Goals

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)
- Do not add runtime layers beyond the five-layer core.
- Do not force heavy integrations into core dependencies.
- Do not rewrite final design docs; align them to ADR SSOT.
- Do not add metaphor-first wrappers that introduce new runtime semantics in core.
- Do not add a proprietary pipeline DSL parser or orchestrator runtime into core.
- Do not preserve a Field facade in core; absorb capabilities directly.
- Do not conflate core DI DSL (`di.py`) with pipeline DSL (extension-only).
- Do not treat zero-dependency as a design goal; prefer curated mature packages where they reduce
  risk.

**Continued**:

- Do not add IO/State/Reader/Writer monads or typeclass machinery to core; keep FP adapters in
  extensions.
