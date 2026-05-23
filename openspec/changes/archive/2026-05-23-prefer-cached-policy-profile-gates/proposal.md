# Prefer Cached Policy Profile Gates

## Summary

Update quality-gate skill guidance so changed-scope policy validation defaults to the cached policy
profiles that the repository already exposes.

## Why

- The repository now has `fast-cached` and `full-cached` policy profiles with runtime caches
  enabled.
- Quality-gate skill guidance still leads with raw `--mode fast` and `--mode full` examples.
- That guidance is correct but not optimal: it preserves a slower loop as the default and weakens
  the skills system as a practical execution mechanism.

## What Changes

- Prefer `di-effect policy run --profile fast-cached --working-tree-scope` for mixed or
  contract-sensitive changed-scope validation.
- Prefer `di-effect policy run --profile full-cached` for hardened closure when full policy is
  required.
- Keep raw `--mode` commands as explicit fallback or profile-diagnosis tools rather than the default
  guidance.
- Align skill proof and activation-contract closure commands with the cached profile default.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=quality-gate-skill-profile-defaults; reuse=extend;
  change=quality-gate skill guidance prefers cached policy profiles for changed-scope and hardened
  closure loops while preserving raw mode commands as fallback diagnostics; facet:lifecycle=runtime,
  validation; facet:surface=skills,schema

## Impact

- Agents should spend less time in avoidable local policy reruns.
- The skills portfolio keeps runtime guidance aligned with the policy profile SSOT.
