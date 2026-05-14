# How to Read SSOT Documentation

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Docs Index](../README.md)

This repository is easiest to read kernel-first. Start from the source of judgment, resolve the
subject you are touching, then read only the owner surfaces and proof lanes needed for that subject.

## Reading Protocol

1. Anchor on [Tao](../../system/tao.md) when a question is about judgment, boundary, compression, or
   whether a mechanism should exist.
1. Use [Docs Index](../README.md) to find the canonical SSOT surface for the subject.
1. Use [Rules](../../rules/README.md) only for operating behavior: loading order, mutation
   discipline, validation, stop conditions, and escalation.
1. Use [OpenSpec changes](../../openspec/changes/README.md) when a transition changes live behavior,
   acceptance semantics, or governed capability contracts.
1. Use Chronicle, evidence directories, and gate output as the record of what actually happened.

Do not read every document before acting. Resolve the smallest subject closure that can answer the
question and expand only when authority, evidence, or proof points outside that closure.

## Onboarding Navigation

| Need                                              | Start                                            |
| ------------------------------------------------- | ------------------------------------------------ |
| First checkout and first task worktree            | [Getting Started](getting-started.md)            |
| Current documentation zones and metadata surfaces | [SSOT Documentation Structure](doc-structure.md) |
| Rule authority and agent worktree discipline      | [Rules Overview](rules-overview.md)              |
| Engineering style and metadata conventions        | [Guidelines Overview](guidelines-overview.md)    |
| Branch roles, checks, docs edits, and submit flow | [Contributing](contributing.md)                  |

## By Time Available

### 10 Minutes

1. [Tao](../../system/tao.md)
1. [Docs Index](../README.md)
1. [Getting Started](getting-started.md#first-session-path)

### 30 Minutes

1. [Tao](../../system/tao.md)
1. [Repository Layout](../guides/reference/repo-layout.md)
1. [Agent Guide](../../rules/agents/agents.md), if you are operating as an agent
1. [Runbook Registry](../guides/reference/runbook-registry.md)

### 2 Hours

1. [Docs Index](../README.md#kernel-first-entry)
1. [ADR Index](../adr/adr-index.md)
1. [DEC Index](../dec/dec-index.md)
1. [Framework Overview](../architecture/framework-overview.md)
1. [OpenSpec Specs](../../openspec/specs/README.md)

## By Role

### Contributor

Read [Getting Started](getting-started.md), then [Contributing](contributing.md). Keep the primary
checkout on `dev`, implement from a linked `task/*` worktree, and publish only `submit/*` when a
remote review branch is needed.

### Agent

Read [Agent Guide](../../rules/agents/agents.md),
[Coordination](../../rules/agents/coordination.md), [Autonomy](../../rules/agents/autonomy.md), and
the active directive from [Active Agent Directives](../../rules/agents/directives.md). Before
tracked edits, resolve skill activation and control-plane sync-state for the affected path.

### Architecture Reviewer

Read [Tao](../../system/tao.md), [Architecture README](../architecture/README.md),
[ADR Index](../adr/adr-index.md), [DEC Index](../dec/dec-index.md), and relevant OpenSpec specs.
Architecture changes must update the normative owner before lower-level guides or projections.

### Data Platform Builder

Start at [Data Platform Guides](../guides/data-platform/README.md), then read the relevant
connector, PIT/CDC, runtime, or operations guide. Use ADRs only when the guide points at a durable
architectural decision.

### Operator

Start with [Runbook Registry](../guides/reference/runbook-registry.md),
[CI Contract](../operations/ci-contract.md), [CI Checklist](../operations/ci-checklist.md), and
runtime guides under [Operations](../operations/). Prefer exact runbook commands over ad hoc shell
recipes.

### Documentation Maintainer

Read [Documentation Operating Model](../guides/reference/documentation-operating-model.md),
[Registry Guide](../operations/registry-guide.md),
[Document Metadata](../../rules/guidelines/metadata.md), and this onboarding folder. Treat
`docs/_meta/` and generated catalogs as governed projections, not free-form prose.

## By Goal

| Goal                             | Minimum closure                                                                                                                                                   |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Understand repository governance | [Tao](../../system/tao.md), [Rules](../../rules/README.md), [Agent Guide](../../rules/agents/agents.md)                                                           |
| Implement a feature              | [Getting Started](getting-started.md), relevant OpenSpec spec, package README, focused tests                                                                      |
| Edit documentation               | [Contributing](contributing.md#documentation-changes), [Document Metadata](../../rules/guidelines/metadata.md), [Registry Guide](../operations/registry-guide.md) |
| Review a branch                  | [Contributing](contributing.md#branch-roles), [Runbook Registry](../guides/reference/runbook-registry.md), relevant evidence paths                                |
| Debug CI or local gates          | [CI Contract](../operations/ci-contract.md), [CI Checklist](../operations/ci-checklist.md), [Runbook Registry](../guides/reference/runbook-registry.md)           |

## Reading Discipline

- Prefer canonical owner surfaces over generated views.
- Prefer machine-readable authority over repeated prose.
- Prefer exact `di-effect ...` runbook commands over legacy script names.
- Stop and resolve authority when two pages claim to own the same fact.
- Keep evidence with the transition: command output, `var/evidence/<tag>/`, generated artifacts, or
  control-plane handoff records.
