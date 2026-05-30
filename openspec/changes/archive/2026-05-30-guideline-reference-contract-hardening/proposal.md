# Proposal: Guideline Reference Contract Hardening

---

## Why

The rules guideline taxonomy already has one machine-readable owner in
`.config/tooling/repo/agent_guide_contract.toml`, and the rendered entrypoint/index blocks are
derived from that owner. Two smaller contract gaps remain:

- reference appendices are required by prose to declare the `reference-only` role in their
  `Contract`, but the checker accepts the marker anywhere in the document;
- guideline route steps can degrade into an empty load list because path lists are normalized but
  not required to contain at least one resolved target.

The targeted guideline docs fast check also exposed one stale appendix owner link. That is concrete
evidence that reference surfaces need tighter owner-link and contract discipline, not another
guideline document.

---

## What Changes

In scope:

- Require configured guideline route steps to name at least one path.
- Require reference appendix `reference-only` markers inside the `Contract` section.
- Fix the stale full decision matrix owner anchor.
- Add focused tests and an OpenSpec scenario for the guide contract hardening.

Out of scope:

- Rewriting the guideline taxonomy or adding new guideline files.
- Adding a new policy file, parser, datastore, or rules engine.
- Changing historical archive documents.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=guideline-reference-contract; reuse=extend; change=the guide
  contract checker enforces reference-only appendix markers in the Contract section and rejects
  empty guideline route loads from the existing policy owner; facet:surface=docs,cli,schema;
  facet:lifecycle=validation

---

## Impact

- Affected policy/checker:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/agent_guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`

- Affected docs:

  - [Full Decision Matrix Reference][guide-full-decision-matrix]

- Operational risk:

  - `di-effect control-plane check guide` fails earlier for malformed guideline route or appendix
    contract edits that docs/link checks would otherwise catch at a weaker semantic boundary.

[guide-full-decision-matrix]: ../../../../rules/guidelines/appendices/full_decision_matrix_reference.md
