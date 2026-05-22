---
name: di-effect-openspec-governance
description: Govern OpenSpec changes in di-effect with the official CLI-first workflow, shared agent-agnostic OpenSpec action skills, capability taxonomy guardrails, and repo-specific policy. Use when work touches openspec/, capability split or merge decisions, change proposal/apply/archive flow, archive normalization, or repository-specific OpenSpec governance.
---

# DI Effect OpenSpec Governance

---

## Overview

Use this skill to keep OpenSpec work aligned with the official artifact graph while preserving
repo-local guardrails and agent-agnostic reuse.

---

## Workflow

1. Start from official OpenSpec surfaces.
1. Use `openspec list`, `openspec status --change <slug> --json`,
   `openspec instructions <artifact> --change <slug> --json`, `openspec validate`,
   `openspec archive`, `openspec schema which di-effect-spec-driven`,
   `openspec schema validate di-effect-spec-driven`, and `openspec update` before inventing custom
   flows.
1. Treat the shared tracked OpenSpec action skills as the canonical agent-facing layer.
1. Use [`skills/openspec-change-propose/`](../openspec-change-propose/SKILL.md),
   [`skills/openspec-change-apply/`](../openspec-change-apply/SKILL.md),
   [`skills/openspec-change-archive/`](../openspec-change-archive/SKILL.md), and
   [`skills/openspec-change-explore/`](../openspec-change-explore/SKILL.md) as the reusable workflow
   entry points across agent backends.
1. Keep live truth and change state in the canonical locations.
1. Treat capability specs under [`openspec/specs/`](../../openspec/specs/README.md)
   (`openspec/specs/<capability>/spec.md`) as the only live current truth.
1. Keep active work under [`openspec/changes/`](../../openspec/changes/README.md)
   (`openspec/changes/<slug>/`) and archive only via official `openspec archive <slug>` semantics.
1. For canonical repo closeout, use `openspec archive <slug> --yes` or the delegated
   `di-effect repo openspec official archive <slug> --yes`, then run
   `di-effect repo openspec archive-layout --check` and
   `di-effect repo openspec check live-spec-diff`.
1. Treat [`openspec/schemas/di-effect-spec-driven/`](../../openspec/schemas/di-effect-spec-driven/)
   as the canonical repo-owned schema layer.
1. Keep repository-owned reusable workflow guidance under [`skills/`](../README.md).
1. Use this skill as the cross-agent entry point and extend official bridge behavior instead of
   replacing it.
1. Govern capability granularity explicitly.
1. Update capability design companions under [`openspec/specs/`](../../openspec/specs/README.md)
   (`openspec/specs/<capability>/design.md`) when ownership, exclusions, or split or merge triggers
   change.
1. Promote a new top-level capability only when it has independent requirements, a distinct proof
   surface, and separable cadence or ownership.
1. Keep machine-readable progress truthful.
1. Update `tasks.md` checkboxes as work progresses; status blocks are advisory only.
1. Reuse existing validators and archive normalizers rather than hand-rolling new checks.

---

## Decision Rules

- If the request is about implementation under [`packages/`](../../packages/), command-plane
  entries, [`tests/`](../../tests/), or [`tools/`](../../tools/README.md), hand off to
  `$di-effect-code-change-implementation` after the OpenSpec context is in place.
- If a host-specific adapter exists, treat it as a local consumer of the tracked shared skills
  rather than repository truth.
- If any wrapper still describes manual folder moves or `repo openspec archive-change`, treat it as
  stale and use the official CLI archive command plus archive-layout and live-spec-diff validation
  instead.
- If archive layout drifts, use the existing normalizer and artifact-path checks instead of
  hand-editing archive folders.
- If capability boundaries feel too coarse, update the boundary map first and only promote a new
  top-level capability when the MECE promotion test passes.
- Stop when official `openspec status` or `openspec instructions` contradict repo memory; the CLI
  payload wins until the underlying schema or artifact is explicitly fixed.

---

## References

- OpenSpec workflow reference:
  [references/openspec_workflow_reference.md](references/openspec_workflow_reference.md)
