# 01.01 - IR Execution Plan (Pipeline + Query IR + Audit Envelope)

- **Document Series**: 01 Planning (Part 1/1)
- **Previous**: [../00/05_ECOSYSTEM_PLAN_APPENDIX.md](../00/05_ECOSYSTEM_PLAN_APPENDIX.md)
- **Next**: -
- **Reading Time**: 20 minutes
- **Last Updated**: 2026-02-26
- **Status**: Active
- **Status Notes**: Active (ADR-037 accepted; Phase 0 delivered; Phase 1 scaffolded)
- **Version**: 0.1
- **Decision Date**: 2026-02-26
- **Scope**: IR foundation, Substrait logical IR, audit envelope, dual-path migration
- **Owner**: Architecture Committee
- **Reference map**:
  [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

---

## 1. Executive Summary

This plan delivers a minimal, audit-grade IR foundation in under one month while keeping legacy
execution stable. It introduces Pipeline IR + Substrait logical IR, a mandatory audit envelope, and
CAS-backed artifacts, with a dual-path migration strategy (`legacy|shadow|ir_first`).

Key outcomes in the first month:

- Stable IR artifacts with deterministic hashing.
- Audit envelope enforced on all runs.
- Substrait logical IR generation for SQL steps (shadow mode).

---

## 2. Goals

- Establish Pipeline IR as the canonical semantic artifact.
- Introduce Substrait logical IR for relational steps.
- Enforce audit envelope fields across execution paths.
- Keep legacy execution unaffected during initial rollout.

---

## 3. Non-goals

- Replacing core runtime semantics (Result/Effect/Computation/Injector).
- Delivering full physical-plan optimization.
- Forcing DolphinDB to execute Substrait directly.
- Removing legacy execution paths in this phase.

---

## 4. Dependencies

- ADR-037 (IR foundation and audit envelope).
- ADR-034 (Pipeline DSL contract).
- ADR-035 (Adapter parity rules).
- Policy registry SSOT (`di_effect_data/policy/registry.toml`).

---

## 5. Phase Plan (Month 1)

| Phase | Scope                               | Exit Criteria                                |
| ----- | ----------------------------------- | -------------------------------------------- |
| 0     | Pipeline IR + hash + CAS + envelope | Stable hashes and audit fields in all runs   |
| 1     | Substrait logical IR (shadow mode)  | Logical IR artifacts generated for SQL steps |

Deliverables (Phase 0):

- Canonical Pipeline IR + hash per spec.
- CAS storage for IR artifacts.
- Audit envelope enforced in run payloads.

Deliverables (Phase 1):

- SQL to logical IR placeholder (`substrait.logical.placeholder`); full Substrait encoding deferred.
- Query IR hash + CAS artifacts.
- IR_MODE switch available (`legacy|shadow|ir_first`).

---

## 6. Cross-Agent Coordination

Evidence locations:

- `var/evidence/2026-02-26_ir_phase0/` (pipeline IR + hashes)
- `var/evidence/2026-02-26_ir_phase1/` (Substrait logical IR artifacts)

Pause and resume rules:

- Pause if audit envelope fields are missing in any run.
- Resume when envelope checks pass and hashes are stable across runs.

Rollback rules:

- Set `IR_MODE=legacy` and disable IR emission if regressions appear.
- Preserve CAS artifacts for audit even on rollback.

---

## 7. Future Phases (Post Month 1)

- Phase 2: Python engine adapter for IR-first execution (DuckDB or Polars).
- Phase 3: Governance hardening and consistency tests.
- Phase 4: Rust canonicalizer and DataFusion adapter.
- Phase 5: Compute Unit Manifest migration.

---

## 8. References

- [../../adr/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md](../../adr/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md)
- [../../guides/data-platform/13_SPEC_PLAN_RUNNER.md](../../guides/data-platform/13_SPEC_PLAN_RUNNER.md)
