# Proposal: Kernel Convergence and Residue Erasure (BP-025)

## Summary
Implement a high-destructive, architectural migration to converge the repository towards a unified 
kernel/package-first model as defined in BP-025. This change replaces legacy `scripts/` with 
`packages/` infrastructure and establishes the "Tao" authority model.

## Rationale
The repository currently suffers from "mixed ontology" where different agents use conflicting 
governance and implementation models. BP-025 defines a series of "Waves" to purge the residue 
and stabilize the core.

## Scope
- Implementation of ADR-038/039/040/041.
- Complete package-first migration of the control plane.
- Retirement of legacy `bootstrap_local_workspace.py` and redirection to `packages/di-effect-tooling`.
- Universal Gate hardening.

## New Capabilities
- `kernel`: primary invariant=packages.di-effect-tooling; reason=BP-025-convergence; change=Implement the unified repository kernel and residue erasure; subject=repo-kernel; reuse=new

## Modified Capabilities
None.
