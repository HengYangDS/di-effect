# Change: AI Assistant Rules Projection Closure

## Why

`.aiassistant/rules` is tracked and already covered as a host guidance projection, but its files are
not closed by the same guide-contract taxonomy that governs canonical agent and guideline rule
surfaces. That leaves two drift paths:

- a host-specific rule can be added without a declared projection role;
- stale wrapper guidance can survive even when canonical repo rules have moved on.

The current repository proves the gap: `di-effect control-plane check guide` passes while
`.aiassistant/rules/python-implementation.md` still says to preserve pre-floor Python compatibility.

## What Changes

- Add `.aiassistant/rules` projection taxonomy rows to
  `.config/tooling/repo/agent_guide_contract.toml`.
- Extend guide-contract enforcement so tracked AI Assistant rule files must be classified exactly
  once, remain thin host adapters, carry `apply: always`, stay under the line budget, and avoid
  retired compatibility claims.
- Project the `.aiassistant/rules` role map into `.aiassistant/rules/README.md` from the same
  contract owner.
- Update the stale Python rule text to the active Python 3.12 floor.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=host-rule-projection; reuse=extend; change=AI Assistant project
  rules become a guide-contract-governed host projection instead of hand-maintained wrapper prose;
  facet:surface=docs

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/docs/governance.toml`
  - `.aiassistant/rules/*.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/**`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/agent_guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - focused guide-contract and auto-block tests

- Affected specs:

  - `openspec/specs/agent-surface-contracts/spec.md`

- Risks:

  - Over-constraining host wrapper files could make local IDE guidance hard to maintain.
  - Under-constraining them preserves the current drift channel.
