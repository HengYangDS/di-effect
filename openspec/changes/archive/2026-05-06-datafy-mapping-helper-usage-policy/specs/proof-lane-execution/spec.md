# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Mapping-Helper Proof Rules Derive From Tracked Repo Policy

The mapping-helper proof lane MUST keep

```text
packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
```

as its stable CLI entrypoint, but its governed rule inventory MUST be derived from a tracked repo
policy surface through typed loader code instead of a hard-coded Python constant block.

#### Scenario: checker loads governed inventory from tracked policy

- GIVEN maintainers update mapping-helper proof inventory
- WHEN

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  resolves scan roots, allowlists, helper exception rules, TOML write markers, or operator hint text

- THEN it MUST source those values from `.config/tooling/repo/mapping_helper_usage.toml` through
  `di_effect_tooling.repo.mapping_helper_usage_policy`
- AND the proof lane MUST preserve the existing `check_mapping_helper_usage.py` execution surface
- AND violation categories and operator guidance MUST remain semantically equivalent to the
  pre-policy behavior
