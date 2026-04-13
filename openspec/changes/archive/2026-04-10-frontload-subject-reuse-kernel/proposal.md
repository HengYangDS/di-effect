# Proposal: Frontload Subject Reuse Kernel

______________________________________________________________________

## Why

The repository now enforces a stronger planning kernel around stable `subject=` and explicit
`reuse=` decisions across proposal validation, active-change completeness, shared OpenSpec skills,
and governance reflection outputs. That is the right direction, but the live OpenSpec truth does
not yet record that kernel explicitly.

Without a tracked change, the governance system evolves by implementation residue instead of by its
own normative workflow. The repository needs one formal change that records the frontloaded routing
kernel, the `reuse=extract` design gate, and the reflection surface that keeps those decisions
visible after execution.

______________________________________________________________________

## What Changes

In scope:

- Formalize active proposal preflight around stable `subject=` and explicit `reuse=` decisions.
- Require `design.md` when an active change declares `reuse=extract`.
- Align shared propose surfaces with the same subject/reuse preflight before artifact drafting.
- Expose active change subject, reuse, and routing-governance findings through the existing
  governance reflection report.

Out of scope:

- Introducing a new top-level capability or a second taxonomy registry.
- Replacing official OpenSpec lifecycle semantics with a repo-local workflow dialect.
- Automating topology rewrites or compaction actions from reflection output alone.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-subject-reuse-kernel; reuse=extend; change=active
  proposal routing MUST classify a stable `subject=` and explicit `reuse=` decision before
  implementation and MUST keep one active subject on one owner surface and one active change at a
  time
- `change-lifecycle`: subject=extract-transition-design-gate; reuse=extend; change=active changes
  that declare `reuse=extract` MUST include `design.md` before completeness passes
- `agent-surface-contracts`: subject=openspec-propose-preflight; reuse=extend; change=shared
  propose surfaces MUST frontload subject and reuse preflight before artifact drafting while
  keeping official OpenSpec CLI semantics primary
- `output-governance`: subject=governance-reflection-routing-signal; reuse=extend; change=
  governance reflection outputs MUST surface active change subject, reuse, and governance-finding
  projections without inventing a second reporting dialect

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `openspec/changes/template.md`
  - `openspec/schemas/di-effect-spec-driven/schema.yaml`
  - `openspec/schemas/di-effect-spec-driven/templates/proposal.md`
  - `openspec/schemas/di-effect-spec-driven/templates/design.md`
  - `skills/openspec-propose/SKILL.md`
  - `skills/openspec-propose/agents/interface.yaml`
  - `skills/di-effect-openspec-workflow/SKILL.md`
  - `skills/di-effect-openspec-workflow/references/openspec_workflow_reference.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/surface_aggregate.py`
  - `scripts/checks/check_openspec_change_completeness.py`
  - `scripts/maintenance/generate_governance_reflection_report.py`
  - targeted tests under `tests/unit/di_effect_tooling/` and `tests/unit/scripts/`

- Interfaces, migrations, or operational risks:

  - active changes that use `reuse=extract` now fail completeness without `design.md`;
  - shared propose guidance becomes stricter about planning before drafting; and
  - governance reflection reports gain active routing sections but stay within the existing report
    surface rather than creating a second meta-governance channel.
