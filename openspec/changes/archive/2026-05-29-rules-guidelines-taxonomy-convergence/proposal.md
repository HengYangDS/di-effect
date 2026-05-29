# Proposal: Rules Guidelines Taxonomy Convergence

---

## Why

[Development Guidelines](../../../../rules/guidelines.md) is the human engineering-guidance
entrypoint, but its split content is not governed by a single physical taxonomy. The current shape
leaves three weak spots:

- [Guidelines Index](../../../../rules/guidelines/README.md) repeats entrypoint behavior instead of
  acting as a directory index.
- [Context and Rationale](../../../../rules/guidelines/context_rationale.md) carries unrelated
  concerns and has become a catch-all.
- `di-effect docs bundle-guidelines` keeps its own source order in Python constants instead of
  deriving it from the rules contract policy.

That makes the rules set closed, but not yet elegant or maintainable as a MECE guidance surface.

---

## What Changes

In scope:

- Add a guidelines taxonomy to `.config/tooling/repo/agent_guide_contract.toml`.
- Enforce guidelines path categories, category overlap, and per-category size limits in
  `di-effect control-plane check guide`.
- Make `di-effect docs bundle-guidelines` derive bundle source order from the same taxonomy.
- Rewrite the guidelines entrypoint/index/rationale surfaces so they express the new
  entrypoint/index/decision/reference/metadata split.

Out of scope:

- Renaming externally linked guideline files.
- Rewriting archived OpenSpec changes or ADR history.
- Adding a second rules registry or a broader documentation framework.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-guidelines-taxonomy; reuse=extend; change=guideline
  split-content taxonomy is declared once, checked by the guide contract, and reused by the
  guideline bundle generator

---

## Impact

- Affected policy/code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/agent_guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/guidelines/bundle.py`
  - focused unit tests for guide policy, guide checks, and bundle order

- Affected rules docs:

  - [Development Guidelines](../../../../rules/guidelines.md)
  - [Guidelines Index](../../../../rules/guidelines/README.md)
  - [Context and Rationale](../../../../rules/guidelines/context_rationale.md)

- Risks:

  - Existing external links to `context_rationale.md` anchors must keep resolving.
  - Bundle output may drift until regenerated locally; generated `var/` output remains untracked.
