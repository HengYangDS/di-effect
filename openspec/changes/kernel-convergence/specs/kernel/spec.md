# Spec: Kernel Convergence

## Goal
Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages
provide the authoritative bootstrap and execution environment, replacing legacy top-level scripts.

## Requirements
- `bootstrap_local_workspace.py` legacy shims must redirect to the new package-based entry points.
- The repository must maintain a "ready" status according to the new `di-effect-cli doctor` implementation.
- All core governance ADRs (ADR-038 to 041) must be implemented and enforced by policy.
