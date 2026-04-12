# Proposal: Kernel Convergence and Residue Erasure (BP-025)

## Summary
<<<<<<< HEAD
Implement a high-destructive, architectural migration to converge the repository towards a unified
kernel/package-first model as defined in BP-025. This change replaces legacy `scripts/` with
`packages/` infrastructure and establishes the "Tao" authority model.

---
## Rationale
The repository currently suffers from "mixed ontology" where different agents use conflicting
governance and implementation models. BP-025 defines a series of "Waves" to purge the residue
and stabilize the core.

---
## Scope
- Implementation of ADR-038/039/040/041.
- Complete package-first migration of the control plane.
- Retirement of legacy `bootstrap_local_workspace.py` and redirection to `packages/di-effect-tooling`.
- Universal Gate hardening.

---
## Why
The repository's core bootstrap and governance logic has drifted across multiple top-level scripts, creating maintenance overhead and making it difficult to enforce architectural invariants. Moving to a package-first core centralizes authority and enables strict gate enforcement.

---
## What Changes
- Migration of environment and workspace bootstrap logic from `scripts/` to `packages/di-effect-tooling`.
- Formalization of `di-effect-cli` as the single authoritative entry point for developers.
- Hardening of the Universal Gate to prevent non-canonical logic from being introduced.

---
## New Capabilities
- `kernel`: primary invariant=packages.di-effect-tooling; reason=BP-025-convergence; change=Implement the unified repository kernel and residue erasure; subject=repo-kernel; reuse=new

---
||||||| cdf0a5b61
---
Implement a high-destructive, architectural migration to converge the repository towards a unified
kernel/package-first model as defined in BP-025. This change replaces legacy `scripts/` with
`packages/` infrastructure and establishes the "Tao" authority model.

---
## Rationale
The repository currently suffers from "mixed ontology" where different agents use conflicting
governance and implementation models. BP-025 defines a series of "Waves" to purge the residue
and stabilize the core.

---
## Scope
- Implementation of ADR-038/039/040/041.
- Complete package-first migration of the control plane.
- Retirement of legacy `bootstrap_local_workspace.py` and redirection to `packages/di-effect-tooling`.
- Universal Gate hardening.

---
## Why
The repository's core bootstrap and governance logic has drifted across multiple top-level scripts, creating maintenance overhead and making it difficult to enforce architectural invariants. Moving to a package-first core centralizes authority and enables strict gate enforcement.

---
## What Changes
- Migration of environment and workspace bootstrap logic from `scripts/` to `packages/di-effect-tooling`.
- Formalization of `di-effect-cli` as the single authoritative entry point for developers.
- Hardening of the Universal Gate to prevent non-canonical logic from being introduced.

---
## New Capabilities
- `kernel`: primary invariant=packages.di-effect-tooling; reason=BP-025-convergence; change=Implement the unified repository kernel and residue erasure; subject=repo-kernel; reuse=new

>>>>>>> dev
---
## Modified Capabilities
None.
