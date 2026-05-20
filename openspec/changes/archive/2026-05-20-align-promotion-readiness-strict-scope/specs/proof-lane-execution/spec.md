# Spec: Promotion Readiness Strict Scope Alignment

---

## Subject: repo.autonomy.promotion_readiness

---

## ADDED Requirements

### Requirement: Promotion Readiness Mirrors Strict Markdown Format Checks

Promotion-readiness strict gates MUST check changed Markdown targets with the same stale-cache
posture as strict-push full policy.

#### Scenario: strict Markdown readiness is uncached

- GIVEN promotion-readiness builds strict publication gates with changed Markdown targets
- WHEN the strict Markdown format gate is materialized
- THEN the gate command MUST run `docs check quality markdown-format` without `--cache`
- AND the remediation command MUST remain `docs format markdown --include-ssot`

### Requirement: Execution Capsule Exposes Effective Fresh-Proof Readiness

The execution capsule MUST distinguish raw fail-closed readiness payload status from effective
strict-push readiness proven by a fresh passing promotion proof.

#### Scenario: fresh proof closes checks-not-run blocker

- GIVEN the raw promotion-readiness payload is blocked only because checks were not run in the
  read-only capsule projection
- AND the latest promotion proof is fresh, passed, and promotion-ready
- WHEN the execution capsule summarizes publication readiness
- THEN the capsule MUST expose effective promotion readiness as ready
- AND unresolved effective blockers MUST be empty
