# Architecture Overview

This repo is a monorepo for the di-effect ecosystem. The core design is
captured in the SSOT design documentation under docs/ssot.

## System Layers

- Core runtime: packages/di-effect-core
- Compatibility shims: packages/di-effect-compat
- Optional helpers: packages/di-effect-stdlib and extension packages
- Data platform DSL: packages/di-effect-data and packages/di-effect-dataeng
- Orchestration contract: packages/di-effect-orchestration

## Architectural References

- SSOT index: docs/ssot/README.md
- Core architecture: docs/ssot/core/01/01_LAYERS_DSL.md
- Concurrency and graph model: docs/ssot/core/01/02_CONCURRENCY_GRAPH.md
- ADR index: docs/ssot/adr/README.md
- Design style guide: docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md

## Repository Structure

- packages/: Source packages (src layout, Hatchling)
- docs/: Design and reference docs
- scripts/: Policy gates and automation
- examples/: Minimal end-to-end flows

## Design Principles

- Immutable, versioned core data structures
- Compatibility-first (Python 3.6+)
- Clear boundaries between core and extensions
- SSOT documentation for all design decisions
