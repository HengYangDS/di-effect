# Spec: Kernel Convergence

## Goal

\<<\<<\<<< HEAD

Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages
provide the authoritative bootstrap and execution environment, replacing legacy top-level scripts.

______________________________________________________________________

## ADDED Requirements

### Requirement: Governance Package Core

The repository MUST establish `packages/di-effect-tooling` as the core governance package.

#### Scenario:

When a developer runs a repository-level operation, the logic must be sourced from the `di-effect-tooling` package rather than top-level scripts.

### Requirement: Unified CLI Entry Point

The repository MUST implement `di-effect-cli` as the unified entry point.

#### Scenario:

When checking environment readiness, the developer must use `di-effect env doctor`.

### Requirement: Universal Gate Hardening

The Universal Gate MUST be elevated to strict-blocking mode.

#### Scenario:

When a commit is made that violates architecture contracts, the pre-commit hook must block the operation.

### Requirement: Legacy Script Decommissioning

Legacy top-level script logic in `scripts/env/` MUST be decommissioned.

#### Scenario:

______________________________________________________________________

## ||||||| cdf0a5b61

Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages
provide the authoritative bootstrap and execution environment, replacing legacy top-level scripts.

______________________________________________________________________

## ADDED Requirements

### Requirement: Governance Package Core

The repository MUST establish `packages/di-effect-tooling` as the core governance package.

#### Scenario:

When a developer runs a repository-level operation, the logic must be sourced from the `di-effect-tooling` package rather than top-level scripts.

### Requirement: Unified CLI Entry Point

The repository MUST implement `di-effect-cli` as the unified entry point.

#### Scenario:

When checking environment readiness, the developer must use `di-effect env doctor`.

### Requirement: Universal Gate Hardening

The Universal Gate MUST be elevated to strict-blocking mode.

#### Scenario:

When a commit is made that violates architecture contracts, the pre-commit hook must block the operation.

### Requirement: Legacy Script Decommissioning

Legacy top-level script logic in `scripts/env/` MUST be decommissioned.

#### Scenario:

> > > > > > > dev
> > > > > > > Direct execution of legacy environment management scripts must be replaced by CLI commands.
