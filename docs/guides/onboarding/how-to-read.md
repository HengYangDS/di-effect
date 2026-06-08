# How to Read SSOT Documentation

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Docs Index](../../README.md)

Read this repository kernel-first. Start from Tao, resolve the subject you are touching, then expand
only to the owner surfaces and proof lanes required by that subject. The goal is not maximum
reading. The goal is correct closure with the least duplicated context.

## Subject Closure

Before opening more documents, answer five questions:

1. What governed subject is being changed or judged?
1. Which surface owns the subject truth?
1. Which transition path is allowed to mutate it?
1. Which proof lane records that the transition worked?
1. Which stop condition blocks closeout or publication?

If any answer is missing, keep reading at the nearest owner surface. Do not create a new
explanation, wrapper, or checklist to compensate for an unresolved owner.

---

## Authority Path

1. Read [Tao](../../../system/tao.md) for judgment, boundary, compression, and evidence
   interpretation.
1. Use [Docs Index](../../README.md) to find the canonical SSOT, ADR, DEC, guide, or runbook owner.
1. Use [OpenSpec changes](../../../openspec/changes/README.md) when a transition changes live
   behavior, acceptance semantics, or governed capability contracts.
1. Use machine policy under `docs/_meta/` or `.config/tooling/repo/` when a schema, registry,
   manifest, or command contract owns the fact.
1. Use [Rules](../../../rules/README.md) for operating behavior: loading order, mutation discipline,
   validation, stop conditions, and escalation.
1. Treat Chronicle, evidence directories, and gate output as the record of what happened.

Do not read every document before acting. Resolve the smallest subject closure that can answer the
question, then expand when authority, evidence, or proof points outside that closure.

---

## Onboarding Entry Points

- First checkout and task worktree: [Getting Started](getting-started.md).
- Current docs zones and metadata surfaces: [SSOT Documentation Structure](doc-structure.md).
- Rule-system entry and agent worktree discipline: [Rules Overview](rules-overview.md).
- Engineering guideline and metadata conventions: [Guidelines Overview](guidelines-overview.md).
- Branch roles, checks, docs edits, and review flow: [Contributing](../../../CONTRIBUTING.md).

---

## Time Boxes

### 10 Minutes

1. [Tao](../../../system/tao.md)
1. [Docs Index](../../README.md)
1. [Getting Started](getting-started.md#session-contract)

### 30 Minutes

1. [Tao](../../../system/tao.md)
1. [Repo Layout and Artifact Policy](../reference/repo-layout.md)
1. [Agent Guide](../../../rules/agents/agents.md), if operating as an agent
1. [Runbook Registry](../reference/runbook-registry.md)

### 2 Hours

1. [Docs Index](../../README.md#kernel-first-entry)
1. [ADR Index](../../decisions/adr/adr-index.md)
1. [DEC Index](../../decisions/dec/dec-index.md)
1. [Framework Overview](../../architecture/framework-overview.md)
1. [OpenSpec Specs](../../../openspec/specs/README.md)

---

## Role Closures

### Contributor

Read [Getting Started](getting-started.md), then [Contributing](../../../CONTRIBUTING.md). Keep the
primary checkout on `dev`, implement from a linked `task/*` worktree, and publish only `submit/*`
when a remote review branch is needed.

### Agent

Read [Agent Guide](../../../rules/agents/agents.md),
[Coordination](../../../rules/agents/protocol/coordination.md),
[Autonomy](../../../rules/agents/protocol/autonomy.md), and the active directive from
[Active Agent Directives](../../../rules/agents/directives/active.md). Before tracked edits, resolve
path-specific skill activation and keep control-plane sync-state current.

### Architecture Reviewer

Read [Tao](../../../system/tao.md), [Architecture README](../../architecture/README.md),
[ADR Index](../../decisions/adr/adr-index.md), [DEC Index](../../decisions/dec/dec-index.md), and
relevant OpenSpec specs. Architecture changes must update the normative owner before lower-level
guides or projections.

### Data Platform Builder

Start at [Data Platform Guides](../data-platform/README.md), then read the relevant connector,
PIT/CDC, runtime, or operations guide. Use ADRs when a guide points at a durable architectural
decision.

### Operator

Start with [Runbook Registry](../reference/runbook-registry.md),
[CI Contract](../../operations/ci-contract.md), [CI Checklist](../../operations/ci-checklist.md),
and runtime guides under [Operations](../../operations). Prefer exact runbook commands over ad hoc
shell recipes.

### Documentation Maintainer

Read [Documentation Operating Model](../reference/documentation-operating-model.md),
[Registry Guide](../../operations/registry-guide.md),
[Document Metadata](../../../rules/guidelines/metadata/document-metadata.md), and this onboarding
folder. Treat `docs/_meta/` and generated catalogs as governed projections, not free-form prose.

---

## Goal Closures

- Repository governance: [Tao](../../../system/tao.md), [Rules](../../../rules/README.md), and
  [Agent Guide](../../../rules/agents/agents.md).
- Feature implementation: [Getting Started](getting-started.md), the relevant OpenSpec spec, package
  README, and focused tests.
- Documentation edit: [Contributing](../../../CONTRIBUTING.md#documentation-changes),
  [Document Metadata](../../../rules/guidelines/metadata/document-metadata.md), and
  [Registry Guide](../../operations/registry-guide.md).
- Branch review: [Contributing](../../../CONTRIBUTING.md#branch-roles),
  [Runbook Registry](../reference/runbook-registry.md), and task evidence.
- CI or gate debugging: [CI Contract](../../operations/ci-contract.md),
  [CI Checklist](../../operations/ci-checklist.md), and
  [Runbook Registry](../reference/runbook-registry.md).

---

## Reading Stops

- Stop when two pages appear to own the same fact; obey the higher authority and fix the lower
  projection only when it is in scope.
- Stop when command guidance is prose-only; use the
  [Runbook Registry](../reference/runbook-registry.md) or command help for exact invocation.
- Stop when a generated view differs from owner truth; regenerate or check the projection rather
  than editing it by hand.
- Stop when evidence contradicts intent; treat the mismatch as a governed defect, not as a
  documentation preference.
- Keep transition evidence with the task: command output, `var/evidence/<tag>/`, generated
  artifacts, or control-plane handoff records.
