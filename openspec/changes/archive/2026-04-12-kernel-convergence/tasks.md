# Tasks: Kernel Convergence and Residue Erasure

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-12

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Waves

### Wave 1: Architectural Authority Reset (P0) [completed]

- [x] 1.1: Converge on the "Tao" authority model and primary ontology (ADR-038).
- [x] 1.2: Align ADR-039 for unified subject-transition and Docker-first persistence.
- [x] 1.3: Verification of the new authority in `integration/dev`.

### Wave 2: Kernel Execution Convergence (P0) [completed]

- [x] 2.1: Transition core bootstrap tools to `packages/di-effect-tooling`.
- [x] 2.2: Implement residue erasure for legacy script shims (BP-025 2.1-2.13).
- [x] 2.3: Verification of the kernel via Universal Gate strict mode.

### Wave 3: Collaboration Runtime Convergence (P1) [completed]

- [x] 3.1: Retire legacy `scripts/ops/` and `scripts/env/` redirection.
- [x] 3.2: Formalize the `di-effect-cli` as the authoritative control-plane tool.

### Wave 4: Duplication and Compaction Enforcement [completed]

- [x] 4.1: Audit and compact redundant explanations/implementations across all packages.

### Wave 5: Runtime and Chronicle Hardening [completed]

- [x] 5.1: Harden the repository against "mixed-ontology" drift by enabling strict pre-commit gates.

______________________________________________________________________

## Verification Strategy

- **Stage 1 (Local Integration)**: Run `python -m scripts.run.run_policy --mode fast` in `integration/dev` after each Wave.
- **Stage 2 (Universal Gate)**: Elevate `UNIVERSAL_GATE_MIRROR_ENFORCE=1` for Wave 2+ validation.
- **Stage 3 (Environment Doctor)**: All active agents' `doctor` result must remain `ready` post-convergence.
