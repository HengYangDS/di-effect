# Proposal: Structure Actionable Advice Artifacts

---

## Why

Filesystem advice artifacts now prove that advice production ran, but the recommendation row is
still too coarse for agentic continuation. A caller can see that provider action is unsupported, yet
the artifact does not expose the bounded action shape a human or agent needs next: finding, evidence
anchor, replay command, risk, confidence, and explicit human-confirmation/provider-boundary posture.

This keeps the current LTS boundary intact. The improvement is structure and usability, not model
generation or provider execution.

---

## What Changes

In scope:

- Extend filesystem advice recommendation rows into deterministic bounded action rows.
- Preserve the existing advice schema version and existing `action` / `confidence` fields for
  current consumers.
- Add evidence anchor, replay/next-command, risk, confirmation, and unsupported-action fields to
  each row.
- Keep advice local, non-mutating, provider-neutral, and bounded by the existing ref limits.
- Cover the artifact shape with focused filesystem adapter tests and live spec deltas.

Out of scope:

- AI/model-generated advice.
- Provider execution, provider persistence, mutation, rollback, block mode, or auto mode.
- Changing adapter method names or runtime invocation order.
- Activating Python 3.12+ target topology.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-boundaries`: subject=filesystem-governance-advice-action-rows; reuse=extend;
  change=filesystem governance advice artifacts MUST expose bounded actionable recommendation rows
  while preserving provider and mutation isolation; facet:surface=schema; facet:consumer=agent,human;
  facet:authority=repo-local
- `kernel`: subject=transition-filesystem-advice-schema; reuse=extend; change=filesystem adapter
  advice payloads MUST expose stable schema identity plus bounded evidence-anchored next-action
  rows for observe/advise continuation; facet:surface=schema,cli; facet:consumer=agent,human;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/observe.py`
  - `tests/unit/di_effect_governance/test_runtime_filesystem_adapters.py`

- Interfaces, migrations, or operational risks:

  - Existing consumers of `recommendations[*].action` and `recommendations[*].confidence` keep
    working.
  - Advice row content is deterministic and derived only from the plan and evidence bundle.
  - Local advice artifacts remain refs and recommendations only; they do not authorize execution.
