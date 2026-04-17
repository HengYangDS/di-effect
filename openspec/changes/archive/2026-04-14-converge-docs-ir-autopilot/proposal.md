# Proposal: Converge Docs, IR, and Autopilot

- **ID**: `converge-docs-ir-autopilot`
- **Owner**: architecture-committee
- **Status**: active
- **Created**: 2026-04-14

## Why

This change delivers the remaining phases of the Tao System Full Landing Plan (BP-026), specifically the documentation convergence by topic ownership and the installation of the meta-thinking self-repair loop. It also advances the IR Execution Plan (ADR-037) to deliver stable cross-language canonicalization and Substrait-based logical adapters, and moves the Multi-Agent Coordination roadmap toward full autopilot maturity.

---

## What Changes

- Migrate all `docs/guides/` documentation to topic-owned `packages/*/docs/` locations.
- Update DocOS registry and toctree generation to support distributed documentation.
- Implement recursive sorted JSON canonicalization in Rust for stable cross-language hashing.
- Deliver functional Substrait logical plan to SQL translation subset in DuckDB adapter.
- Enhance multi-source fusion in `di-effect-data` to support arbitrary source sets.
- Operationalize the meta-thinking loop as a mandatory repository policy gate.
- Standardize Coordination roadmap Phases 7-9 for autonomous repairs and routing.

---

## New Capabilities

None.

---

## Modified Capabilities

- `document-lifecycle`: subject=docos; reuse=extend; change=Support for package-owned documentation truth sources.
- `ir-governance`: subject=canonicalization; reuse=extend; change=Recursive sorted JSON canonicalization in Rust.
- `control-plane-coordination`: subject=autopilot; reuse=extend; change=Define Phase 7-9 for autonomous repairs and routing.
- `data-platform`: subject=fusion; reuse=extend; change=Support for generic multi-source CDC fusion.
- `proof-lane-execution`: subject=governance; reuse=extend; change=Policy gates now include meta-thinking signals.

---

## Impact

- Repository becomes structurally simpler and more self-healing.
- IR hashes match exactly across Python and Rust runtimes.
- Documentation ownership is bound to implementation packages.
- Coordination plane supports unattended multi-agent execution.
