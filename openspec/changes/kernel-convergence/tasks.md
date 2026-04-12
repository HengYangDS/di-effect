# Tasks: Kernel Convergence and Residue Erasure

## Status
- **State**: Implementing
- **Progress**: 2/5 Waves
- **Last Updated**: 2026-04-12

## Waves

### Wave 1: Architectural Authority Reset (P0) [staged]
- [x] 1.1: Converge on the "Tao" authority model and primary ontology (ADR-038).
- [x] 1.2: Align ADR-039 for unified subject-transition and Docker-first persistence.
- [ ] 1.3: Verification of the new authority in `integration/dev` (Wait for integration).

### Wave 2: Kernel Execution Convergence (P0) [in-progress]
- [x] 2.1: Transition core bootstrap tools to `packages/di-effect-tooling`.
- [x] 2.2: Implement residue erasure for legacy script shims (BP-025 2.1-2.13).
- [ ] 2.3: Verification of the kernel via Universal Gate strict mode.

### Wave 3: Collaboration Runtime Convergence (P1)
- [ ] 3.1: Retire legacy `scripts/ops/` and `scripts/env/` redirection.
- [ ] 3.2: Formalize the `di-effect-cli` as the authoritative control-plane tool.

### Wave 4: Duplication and Compaction Enforcement
- [ ] 4.1: Audit and compact redundant explanations/implementations across all packages.

### Wave 5: Runtime and Chronicle Hardening
- [ ] 5.1: Harden the repository against "mixed-ontology" drift by enabling strict pre-commit gates.

---

## Verification Strategy
- **Stage 1 (Local Integration)**: Run `python -m scripts.run.run_policy --mode fast` in `integration/dev` after each Wave.
- **Stage 2 (Universal Gate)**: Elevate `UNIVERSAL_GATE_MIRROR_ENFORCE=1` for Wave 2+ validation.
- **Stage 3 (Environment Doctor)**: All active agents' `doctor` result must remain `ready` post-convergence.
