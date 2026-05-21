# Proposal: Add Eval Coverage For Shared OpenSpec Skills

---

## Why

The repository-specific high-impact skills now publish `eval.yaml` contracts, but the shared
`openspec-*` action skills still show as optional coverage. They are public workflow entry points
with adjacent trigger boundaries, so adding behavior-proof contracts makes the portfolio fully
covered instead of only high-impact covered.

---

## What Changes

In scope:

- Add `eval.yaml` contracts for `openspec-explore`, `openspec-propose`, `openspec-apply-change`, and
  `openspec-archive-change`.
- Cover positive activation, negative activation, boundary activation, and closure validation for
  each OpenSpec action skill.
- Preserve the existing skill bodies and inline-only reference model.

Out of scope:

- Changing OpenSpec command semantics.
- Adding activation-contract rows for the shared action skills.
- Executing prompt text during eval.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=openspec-shared-skill-eval-coverage; reuse=extend;
  change=shared OpenSpec action skills MAY publish eval contracts so the tracked skill portfolio can
  prove action-skill trigger boundaries; facet:lifecycle=validation; facet:surface=skills,docs

---

## Impact

- Affected code/tests:

  - [`skills/openspec-explore/eval.yaml`][ref-1]
  - [`skills/openspec-propose/eval.yaml`][ref-2]
  - [`skills/openspec-apply-change/eval.yaml`][ref-3]
  - [`skills/openspec-archive-change/eval.yaml`][ref-4]

- Interfaces, migrations, or operational risks:

  - No CLI surface changes.
  - Skill-eval report contract and case counts increase; coverage gaps remain zero.

[ref-1]: ../../../../skills/openspec-explore/eval.yaml
[ref-2]: ../../../../skills/openspec-propose/eval.yaml
[ref-3]: ../../../../skills/openspec-apply-change/eval.yaml
[ref-4]: ../../../../skills/openspec-archive-change/eval.yaml
