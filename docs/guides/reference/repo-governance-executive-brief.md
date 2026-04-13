# Repository Governance Executive Brief

- **Status**: Active
- **Last Updated**: 2026-03-05
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Purpose

Provide a decision-focused summary of repository governance for architecture review, technical
leadership review, and release-go/no-go assessment.

Use this brief for speed. Use
[Repository Governance Operating Model](repo-governance-operating-model.md) for full detail,
evidence paths, and complete inventory appendices.

______________________________________________________________________

## Core Thesis

Repository governance is a closed-loop control system:

1. Declare invariants once in policy.
1. Enforce invariants through stable execution boundaries.
1. Prove enforcement with machine-readable evidence.
1. Continuously detect and correct drift.

______________________________________________________________________

## Governance in One View

| Plane                  | Function                                         | Canonical Surface                                                                                                                                                                                                                  |
| ---------------------- | ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Policy declaration     | Define invariant rules once                      | [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), and related `.config/tooling/repo/*.toml` files                                |
| Runtime policy loading | Convert policy files into executable constraints | `di_effect_tooling` policy modules + loaders                                                                                                                                                                                       |
| Gate orchestration     | Execute deterministic gate sequences             | [`justfile`](../../../justfile), [`scripts/README.md`](../../../scripts/README.md) (`scripts/run/*`), [`.githooks/pre-commit`](../../../.githooks/pre-commit), [`.githooks/pre-push`](../../../.githooks/pre-push), hosted CI jobs |
| Gate enforcement       | Check policy, code, docs, and structure          | [`scripts/README.md`](../../../scripts/README.md) (`scripts/checks/*`), [`.githooks/pre-commit`](../../../.githooks/pre-commit), test runners                                                                                      |
| Evidence               | Produce audit artifacts and decision records     | `var/reports/*`, `var/artifacts/*`, `var/evidence/*`                                                                                                                                                                               |

______________________________________________________________________

## Strategic Guardrail

### Docker-first execution boundary

- Local CI gates are container-first by default.
- Commit/push hooks route gate execution through Docker services.
- Boundary conformance is itself checked by code ([`check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py)).
- Break-glass path is explicit and auditable: `DI_EFFECT_ALLOW_HOST_GATES=1`.

### Why this matters

- Maintains local/CI behavioral parity.
- Reduces host-environment variance.
- Converts an operational convention into a checkable contract.

______________________________________________________________________

## Decision Rubric for Governance Changes

Approve a governance change only if all checks are satisfied:

1. **Invariant clarity**: the change protects an explicitly stated invariant.
1. **Declarative source**: policy can be expressed in a canonical control file.
1. **Executable enforcement**: at least one runner/check enforces the rule.
1. **Evidence path**: enforcement creates reviewable output.
1. **Regression guard**: tests fail when the invariant is violated.
1. **Parity validation**: local and CI paths remain behaviorally aligned.

______________________________________________________________________

## Operating Modes

| Mode            | Objective                    | Typical Entry                    |
| --------------- | ---------------------------- | -------------------------------- |
| Fast loop       | rapid local confidence       | `just ci-fast`                   |
| Full gate       | pre-merge confidence         | `just ci`                        |
| Policy focus    | governance-only validation   | `just policy`                    |
| Static quality  | lint/type/format checks      | `just lint`, `just format-check` |
| Test confidence | full and changed-scope tests | `just test`, `just test-changed` |

______________________________________________________________________

## Forward Plan (Complete)

| Stage                | Window     | Goal                                     | Key Actions                                                                                                             | Exit Criteria                                                                        |
| -------------------- | ---------- | ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `baseline_integrity` | Weeks 1-2  | make governance state fully reproducible | lock policy/control-surface inventory; run full local + hosted parity checks; clear existing drift findings             | no unresolved drift findings; registry and policy checks pass on default lane        |
| `boundary_hardening` | Weeks 3-5  | reduce bypass and environment variance   | tighten Docker-first pathways; standardize break-glass usage and evidence; validate hook/CI/justfile boundary alignment | boundary checks pass consistently; no untracked host-only gate paths                 |
| `drift_automation`   | Weeks 6-8  | detect and surface regressions early     | schedule strict drift scans; enforce template/registry sync discipline; track trend deltas in compliance outputs        | scheduled lanes produce stable trend artifacts; drift alerts are actionable          |
| `release_governance` | Weeks 9-12 | convert governance into release contract | formalize go/no-go checklist; bind release readiness to policy + test + evidence gates; define escalation ownership     | release checklist executed with auditable evidence and zero blocking governance gaps |

Execution authority:
[Runbook: Governance Rollout + Closure](runbook-registry.md#runbook-governance-rollout-closure)

### Immediate convergence plan (operational now)

1. Keep `just ci-strict-fastlocal` green as daily control lane.
1. Run parallel remediation streams for type-system debt, prose/doc strictness debt, generated
   artifact freshness, and full strict release-lane parity.
1. Close only when both strict lanes (`ci-strict-fastlocal` and `ci-strict`) pass without
   skip/break-glass fallback.

### Ownership and cadence

- Weekly: governance health review (drift deltas, gate stability, open risks).
- Per PR/MR: apply the governance decision rubric and readiness checklist.
- Per release: execute the `release_governance` stage gate as a hard stop.

______________________________________________________________________

## Primary Risks and Controls

| Risk            | Failure Pattern                       | Control                                              |
| --------------- | ------------------------------------- | ---------------------------------------------------- |
| Policy drift    | same rule encoded in multiple places  | central TOML policy + policy loaders/checks          |
| Runtime drift   | host-only execution diverges from CI  | Docker-first boundary contract + boundary checks     |
| Template drift  | generated CI files manually edited    | CI template consistency checks                       |
| Artifact drift  | outputs leak into non-canonical paths | layout/artifact checks + normalization scripts       |
| Validation gaps | only partial gates run                | full pipeline orchestration + scheduled strict lanes |

______________________________________________________________________

## Governance Readiness Checklist

Use this before merge/release sign-off:

1. Policy and runtime consumers are aligned.
1. Boundary and orchestration checks pass.
1. Registry and documentation checks pass.
1. Tests and coverage gates pass.
1. Compliance artifacts are generated and reviewable.
1. No unresolved drift findings remain in gate outputs.

______________________________________________________________________

## Escalation Path

1. Diagnose failing control surface (policy, boundary, check, or evidence pipeline).
1. Reproduce failure through canonical runner entrypoints.
1. Correct declarative source first, then runtime consumers, then orchestrators.
1. Re-run full gate and confirm evidence artifact updates.

______________________________________________________________________

## Companion Documents

- Detailed operating model:
  [repo-governance-operating-model.md](repo-governance-operating-model.md)
- Command registry:
  [runbook-registry.md](runbook-registry.md)
- CI contract:
  [../../operations/ci-contract.md](../../operations/ci-contract.md)
- CI execution checklist:
  [../../operations/ci-checklist.md](../../operations/ci-checklist.md)
- Execution runbook:
  [Runbook: Governance Rollout + Closure](runbook-registry.md#runbook-governance-rollout-closure)
