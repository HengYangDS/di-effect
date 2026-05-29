# Proposal: Rules Contract Classification MECE

---

## Why

The previous rules-contract closure made every live `rules/**/*.md` document classify through
`.config/tooling/repo/agent_guide_contract.toml`. That closed the set, but it exposed one remaining
MECE issue: `rules/agents/agents.md` is both the base agent guide entrypoint and a declared
`rule_surface`.

Duplicating one document across two policy categories makes future rule growth harder to reason
about and can apply overlapping contract checks without an explicit ownership boundary.

---

## What Changes

In scope:

- Keep `rules/agents/agents.md` as the base agent guide entrypoint.
- Remove its duplicate `rule_surface` declaration.
- Preserve its `Contract` table validation through the base guide contract.
- Make `di-effect control-plane check guide` report any future base/surface/contract classification
  overlap.

Out of scope:

- Renaming or moving rules documents.
- Adding another rules registry or broadening rule globs.
- Changing the rule kernel fields.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-contract-classification; reuse=extend; change=rules
  Markdown classification is closed and mutually exclusive across base, surface, and contract
  categories

---

## Impact

- Affected policy/code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_guide.py`
  - `tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py`

- Interfaces, migrations, or operational risks:

  - Existing guide behavior remains: `rules/agents/agents.md` still gets section, target, marker,
    and Contract-field validation.
  - Future rule policy edits fail closed when one rules document is assigned to more than one
    category.
