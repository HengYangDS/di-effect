# Proposal: Rules Guideline Index Projection

---

## Why

The guideline taxonomy is already owned by `.config/tooling/repo/agent_guide_contract.toml`, and the
bundle order is already derived from that policy. The remaining weak shape is that
[rules/guidelines/README.md][guide-guidelines-index] and
[rules/guidelines/appendices/README.md][guide-guidelines-appendices-index] still hand-maintain their
document lists.

That leaves a DRY gap: the machine policy can be correct while the human index quietly drifts.

---

## What Changes

In scope:

- Register guideline index blocks in the existing docs auto-block policy.
- Render guideline index and appendix index blocks from `agent_guide_contract.toml`.
- Replace hand-maintained guideline index lists with bounded `DOC-AUTO` blocks.

Out of scope:

- Rewriting guideline decision content.
- Adding a new rules registry or a new index-generation command.
- Changing the guideline taxonomy categories.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-guideline-indexes; reuse=extend; change=active guidelines
  index pages must project their document lists from the existing guideline taxonomy owner.

---

## Impact

- Affected policy/code/tests:

  - `.config/tooling/docs/governance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - focused auto-block render tests

- Affected docs:

  - [rules/guidelines/README.md][guide-guidelines-index]
  - [rules/guidelines/appendices/README.md][guide-guidelines-appendices-index]

- Risks:

  - The generated blocks must keep local relative links readable after formatting and archive
    movement.

[guide-guidelines-appendices-index]: ../../../../rules/guidelines/appendices/README.md
[guide-guidelines-index]: ../../../../rules/guidelines/README.md
