# Repository Governance Operating Model

- **Status**: Active
- **Last Updated**: 2026-04-11
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Purpose

Define repository governance from first principles and map each principle to concrete control
surfaces in code, scripts, hooks, CI, and artifacts.

This is a normative operations document. It intentionally avoids a fixed dimension template and
models governance as a system of invariants, control planes, and feedback loops.

Operationally, this document answers three concrete questions:

1. Which files define policy?
1. Which code paths enforce policy?
1. Which reports prove that enforcement happened?

Use this document in two modes:

1. **Decision mode**: read through `First Principles`, `Governance Decision Procedure`, and
   `Change Protocol for Governance Surfaces`.
1. **Audit mode**: read `Control Surface Map`, `Risk Model and Detection`, and the appendices.

______________________________________________________________________

## Position In The Tao System

This guide is a `method/use/evidence` surface for the repository `system` rail. It is not a new
truth center.

- [Tao](../../../system/tao.md) remains the source of judgment and constitution.
- [BP-023](../../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md), [ADR-039](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md), and [ADR-041](../../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md) define kernel and ontology constraints.
- [DEC-009](../../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) defines the active collaboration and projection contract.
- This document explains how those constraints compile into policy files, hooks, runners, reports, and audit loops.

Read this guide after the kernel chain, not before it.

______________________________________________________________________

## Position In The Tao System

This guide is a `method/use/evidence` surface for the repository `system` rail. It is not a new
truth center.

- [Tao](../../../system/tao.md) remains the source of judgment and constitution.
- [BP-023](../../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md), [ADR-039](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md), and [ADR-041](../../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md) define kernel and ontology constraints.
- [DEC-009](../../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) defines the active collaboration and projection contract.
- This document explains how those constraints compile into policy files, hooks, runners, reports, and audit loops.

Read this guide after the kernel chain, not before it.

______________________________________________________________________

## Position In The Tao System

This guide is a `method/use/evidence` surface for the repository `system` rail. It is not a new
truth center.

- [Tao](../../../system/tao.md) remains the source of judgment and constitution.
- [BP-023](../../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md), [ADR-039](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md), and [ADR-041](../../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md) define kernel and ontology constraints.
- [DEC-009](../../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) defines the active collaboration and projection contract.
- This document explains how those constraints compile into policy files, hooks, runners, reports, and audit loops.

Read this guide after the kernel chain, not before it.

______________________________________________________________________

## Non-goals

- This document does not replace product architecture documentation.
- This document does not replace ADR rationale for domain-specific design decisions.
- This document does not prescribe team process outside repository control surfaces.

______________________________________________________________________

## First Principles

1. **Determinism over convenience**: every gate should be reproducible locally and in CI.
1. **Single-source policy**: rules are declared once (TOML) and consumed by code.
1. **Boundary-first execution**: high-impact gates run in controlled runtime boundaries.
1. **Evidence before assertion**: checks emit machine-readable reports and logs.
1. **Progressive strictness**: fast local feedback and stricter scheduled/full lanes coexist.

______________________________________________________________________

## Governance Decision Procedure

For any proposed governance change, apply this sequence without skipping steps:

1. State the invariant the change protects or improves.
1. Place the invariant in declarative policy ([`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), or another `.config/tooling/repo/*.toml` policy) if possible.
1. Implement one runtime consumer for that policy.
1. Add one enforcing check or orchestration gate.
1. Emit one auditable artifact or report.
1. Add or adjust tests that can fail on regression.

______________________________________________________________________

## System Model

The governance system is implemented as five control planes.

| Plane     | Objective                                  | Primary Sources                                                                                                                                                                                                             | Primary Executors                                                                                                                             | Primary Evidence                                     |
| --------- | ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| Policy    | Declare enforceable rules once             | [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), and related `.config/tooling/repo/*.toml` files                         | `di_effect_tooling` policy modules + loaders                                                                                                  | policy logs and policy reports                       |
| Execution | Route checks through stable entrypoints    | [`justfile`](../../../justfile), [`scripts/README.md`](../../../scripts/README.md) (`scripts/run/*`), [`.githooks/pre-commit`](../../../.githooks/pre-commit), [`.githooks/pre-push`](../../../.githooks/pre-push), CI jobs | local runners + hosted CI runners                                                                                                             | gate execution traces                                |
| Assurance | Detect defects, drift, and regressions     | lint/test/doc/schema configs                                                                                                                                                                                                | [`scripts/README.md`](../../../scripts/README.md) (`scripts/checks/*`), test runners, [`.githooks/pre-commit`](../../../.githooks/pre-commit) | test/lint/compliance outputs                         |
| Evidence  | Preserve auditable outputs                 | report/artifact path contracts                                                                                                                                                                                              | gate runners and sync scripts                                                                                                                 | `var/reports/*`, `var/artifacts/*`, `var/evidence/*` |
| Evolution | Keep control surfaces consistent over time | templates, registries, sync policies                                                                                                                                                                                        | [`scripts/README.md`](../../../scripts/README.md) (`scripts/sync/*`, `scripts/maintenance/*`)                                                 | generated registries, drift checks                   |

______________________________________________________________________

## Boundary Contract

### Docker-First Gate Contract

- Local CI orchestration is container-first by design.
- [`scripts/run/run_ci_pipeline.py`](../../../scripts/run/run_ci_pipeline.py) enforces this contract for developer-triggered local CI runs.
- [`.githooks/pre-commit`](../../../.githooks/pre-commit) and [`.githooks/pre-push`](../../../.githooks/pre-push) route gate execution through Docker services.
- [`scripts/checks/check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py) asserts boundary markers in [`justfile`](../../../justfile), hooks, and
  CI runner code.
- Explicit break-glass path: `DI_EFFECT_ALLOW_HOST_GATES=1`.

### Rationale

- **Parity**: local gate behavior should match CI gate behavior.
- **Stability**: reduce environment-dependent variance from host-only execution.
- **Auditability**: boundary decisions must be machine-checkable, not convention-only.

______________________________________________________________________

## Control Surface Map

| Concern                    | Declarative Source                                                                                                                                                                                                          | Runtime Consumer               | Enforcer                                                                                                                                                         | Evidence                                        |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| Execution boundary         | [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml)                                                                                                                     | `execution_boundary_policy.py` | [`run_ci_pipeline.py`](../../../scripts/run/run_ci_pipeline.py), git hooks, [`check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py) | gate logs + compliance checks                   |
| Format selection           | [`.config/tooling/repo/format_selection.toml`](../../../.config/tooling/repo/format_selection.toml)                                                                                                                         | `format/policy.py`             | [`check_format_selection.py`](../../../scripts/checks/check_format_selection.py), formatter hooks                                                                | `var/reports/compliance/format-compliance.json` |
| Lint modes and scopes      | [`.config/tooling/repo/lint_gates.toml`](../../../.config/tooling/repo/lint_gates.toml)                                                                                                                                     | `lint/gate_policy.py`          | [`run_policy.py`](../../../scripts/run/run_policy.py), pre-commit hooks                                                                                          | policy logs and reports                         |
| Config/repo shape          | [`.config/tooling/repo/config_layout.toml`](../../../.config/tooling/repo/config_layout.toml)                                                                                                                               | `config_layout_policy.py`      | [`check_config_layout.py`](../../../scripts/checks/check_config_layout.py)                                                                                       | compliance reports                              |
| Package metadata/layout    | [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`package_data_layout.toml`](../../../.config/tooling/repo/package_data_layout.toml), and other `.config/tooling/repo/package_*.toml` files | `*_policy.py` modules          | package checks + sync scripts                                                                                                                                    | policy report and sync outputs                  |
| Docs governance            | [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), [`doc_registry.toml`](../../../.config/tooling/repo/doc_registry.toml), and related `.config/tooling/repo/doc_*.toml` files                             | doc policy modules             | doc checks and runbooks                                                                                                                                          | docs artifacts and metrics                      |
| Resource governance        | [`.config/tooling/repo/resource_rules.toml`](../../../.config/tooling/repo/resource_rules.toml)                                                                                                                             | `resource_rules_policy.py`     | resource checks and generators                                                                                                                                   | resource registry artifacts                     |
| Test and coverage contract | [`pyproject.toml`](../../../pyproject.toml), [`tox.ini`](../../../tox.ini)                                                                                                                                                  | test runners                   | [`run_tests.py`](../../../scripts/run/run_tests.py), tox, CI jobs                                                                                                | junit, coverage, test reports                   |

______________________________________________________________________

## Lifecycle Flows

These loops form an escalation chain: local feedback -> commit/push enforcement -> hosted CI ->
scheduled assurance.

| Loop                      | Trigger                  | Primary Action                                                                            | Exit Condition                         | Main Outputs                     |
| ------------------------- | ------------------------ | ----------------------------------------------------------------------------------------- | -------------------------------------- | -------------------------------- |
| Developer inner loop      | local edits              | targeted local checks (`just lint`, `just test`, direct runners)                          | local checks pass                      | fast local feedback              |
| Commit gate loop          | `git commit`             | [`.githooks/pre-commit`](../../../.githooks/pre-commit) runs containerized gate set       | all commit-time gates pass             | validated staged changes         |
| Push gate loop            | `git push`               | [`.githooks/pre-push`](../../../.githooks/pre-push) runs fast/full CI pipeline entrypoint | push-time gates pass                   | validated branch updates         |
| Hosted CI loop            | PR/MR/push/scheduled job | policy, pre-commit parity, tests, docs/arch tasks                                         | job matrix passes                      | reports and CI artifacts         |
| Scheduled governance loop | periodic schedule        | slower and stricter lanes (for example security and benchmark delta checks)               | policy threshold and trend checks pass | longitudinal governance evidence |

______________________________________________________________________

## Proof-Lane Semantic Invariants

- `python -m scripts.run.run_policy --mode full` is a semantic contract, not a best-effort hint.
- A governed step that is repo-wide in the full lane MUST execute repo-wide when that lane selects
  it, even if the direct step CLI keeps a changed-only ergonomic default.
- Step-local env flags such as `DI_EFFECT_MODULE_LAYOUT_FULL=1` are orchestration details when the
  lane must preserve a repo-wide contract; they are not an operator prerequisite for
  [RUN-01](runbook-registry.md) `--mode full`.
- Direct step invocations may keep narrower defaults for local iteration, but those defaults MUST
  NOT redefine full-lane evidence, runbook wording, or release-readiness semantics.

______________________________________________________________________

## Operating Commands

| Goal                         | Primary Entry                                 | Notes                                               |
| ---------------------------- | --------------------------------------------- | --------------------------------------------------- |
| Full local CI gates          | `just ci`                                     | Containerized full gate orchestration.              |
| Fast local CI gates          | `just ci-fast`                                | Faster policy/test subset for tight loops.          |
| Policy-only evaluation       | `just policy`                                 | Runs `scripts.run.run_policy`.                      |
| Lint and static checks       | `just lint`                                   | Includes boundary and policy-aware checks.          |
| Formatting and format checks | `just format`, `just format-check`            | Python + markdown + config surfaces.                |
| Full tests                   | `just test`                                   | Uses `scripts.run.run_tests` and coverage contract. |
| Changed-scope tests          | `just test-changed`                           | Diff-driven selection with fallback behavior.       |
| Compliance report            | `python -m scripts.run.run_compliance_report` | Format/resource compliance snapshot.                |

Audit commands (to inspect complete step graphs):

- `python -m scripts.run.run_policy --list`
- `python -m scripts.run.run_ci_pipeline --help`
- `python -m scripts.run.run_tests --help`
- `python -m scripts.run.run_changed_tests --help`

______________________________________________________________________

## Snapshot Metrics

- Policy TOML files: 35
- Lint config files: 19
- CI template/config files: 11
- Git hooks: 6
- Pre-commit hook IDs: 52
- Script files (excluding `__pycache__`): 225
- Package directories: 31
- Test files: 372
- Test split: unit=356, integration=8, property=3, e2e=1, benchmarks=4
- Policy-related tests: 32
- Runtime policy modules (including loader): 29

______________________________________________________________________

## Change Protocol for Governance Surfaces

When changing governance behavior, apply this sequence:

1. Update declarative policy first ([`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml), or another `.config/tooling/repo/*.toml` policy) when applicable.
1. Update runtime policy modules or check runners to consume the policy change.
1. Update orchestration surfaces ([`justfile`](../../../justfile), hooks, CI templates) only after policy/runtime alignment.
1. Add or update tests for both policy logic and boundary enforcement.
1. Regenerate or sync derived artifacts where required (registries, appendices, templates).
1. Run policy and test gates to confirm local/CI parity.

______________________________________________________________________

## Execution Rollout and Closure

The governance program is operationalized through
[Runbook: Governance Rollout + Closure](runbook-registry.md#runbook-governance-rollout-closure).

Use that runbook as the execution authority for stage-by-stage rollout, evidence requirements, and
hard closure criteria.

No rollout stage is considered complete until the runbook hard closure gate passes with no open
drift, assumption revisit flags, or registry mismatch.

______________________________________________________________________

## Risk Model and Detection

| Failure Mode                 | Typical Cause                       | Detection Surface                        | Recovery Path                                                                                         |
| ---------------------------- | ----------------------------------- | ---------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Policy drift                 | manual edits in multiple places     | policy checks, registry checks           | centralize in TOML and rerun policy gates                                                             |
| Host/runtime drift           | host-only execution path            | execution boundary checks, hook failures | run through Docker gate or explicit break-glass                                                       |
| Template drift               | hosted CI file edited directly      | CI template consistency checks           | regenerate from `.config/ci/*.template` (see [`.config/ci/README.md`](../../../.config/ci/README.md)) |
| Artifact drift               | non-canonical outputs in root/tools | root artifact and layout checks          | normalize/clean via maintenance scripts                                                               |
| Incomplete change validation | only partial gates run              | CI failures or policy diff reports       | run `run_ci_pipeline` full mode                                                                       |

______________________________________________________________________

## Completeness Appendices

Appendix inventories were extracted into a dedicated companion document to keep this operating model focused and easier to navigate.

- [Repository Governance Operating Model: Completeness Appendices](repo-governance-operating-model-appendices.md)

Use that appendix document for filesystem-derived A-K inventories (policy files, lint config, CI templates, hooks, scripts, packages, tests, runtime policy modules, runbooks, and rules).
