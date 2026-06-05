# Proposal: policy-mcp-auth-fallback-constant-residue

---

## Why

The MCP auth-token fallback option was retired from work-tracking command surfaces, but policy
constant exports and active operational examples still preserved fallback environment-key names.

Those constants are not read by runtime policy code, and keeping them makes the retired fallback
look like active policy configuration. Active docs should not instruct operators to set keys that no
longer have a runtime contract.

---

## What Changes

In scope:

- Remove the retired MCP auth fallback policy env constants from policy constants.
- Remove semantic-identifier retain entries that protected those retired symbols.
- Remove active operations blueprint examples that set the retired fallback env key.
- Extend residue-boundary to reject retired MCP auth fallback policy env markers.

Out of scope:

- Changing current work-tracking readiness, master-switch, snapshot, or ops-cycle behavior.
- Reintroducing any MCP auth fallback CLI option.
- Rewriting archived historical records that describe the old fallback behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  retired MCP auth fallback policy env markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.policy.model.constants`
  - residue-boundary governance proof
  - semantic identifier policy
  - active operations blueprint examples

- Validation:

  - focused residue-boundary tests
  - semantic identifier review
  - OpenSpec validation and archive layout checks
