# Proposal: agent-harness-external-vocabulary-guard

---

## Why

The harness map now names external analogues such as OpenSpec upstream, GitHub Spec Kit, and
Superpowers as research evidence. The remaining open residue is that the same vocabulary can drift
back into agent activation authority and become an implicit second workflow authority.

The guard should be narrow. Repo-local OpenSpec and MCP remain canonical surfaces. External analogue
terms are allowed in research dossiers and governed OpenSpec rationale, but not in agent-entrypoint
authority text.

---

## What Changes

In scope:

- Extend `di-effect repo check governance agent-harness` with a read-only external vocabulary drift
  check.
- Derive checked target paths from `agent-entrypoints` and `active-directives` surface families in
  `docs/_meta/agent_harness_surface_map.json`.
- Derive forbidden external analogue terms from external reference rows that do not correspond to a
  local surface family.
- Keep repo-local `OpenSpec` and `MCP` wording valid.
- Mark `external-vocabulary-drift-guard` residue closed with proof refs.

Out of scope:

- Banning external reference terms from research dossiers, archived changes, or explicit OpenSpec
  rationale.
- Adding a whole-repository terminology ban.
- Treating MCP or repo-local OpenSpec as external authority drift.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-external-vocabulary-guard; reuse=extend;
  change=agent harness doctor blocks external harness analogue vocabulary from agent activation
  authority surfaces while preserving research/OpenSpec rationale usage; facet:surface=governance;
  facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No new public command.
  - Existing `repo.check.governance.agent-harness` becomes stricter for agent activation authority
    surfaces only.
