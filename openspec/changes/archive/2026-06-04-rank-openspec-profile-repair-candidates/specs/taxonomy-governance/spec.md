## ADDED Requirements

### Requirement: Profile Repair Candidates Preserve Direct Owners

The repository OpenSpec taxonomy MUST treat profile repair candidates as derived maintenance
guidance over live capability owners, capability-local profiles, and the dynamic facet registry.

#### Scenario: repair candidates do not create facet owners

- GIVEN routing-signal evidence recommends reviewing a decision axis, recommended facet value, or
  unused registry axis
- WHEN maintainers evaluate the candidate
- THEN the live `openspec/specs/<capability>/spec.md` path MUST remain the normative capability
  owner
- AND the candidate MUST NOT imply a facet-owned capability split

#### Scenario: profile repair decisions keep SSOT boundaries

- GIVEN repeated profile pressure suggests a maintenance change
- WHEN maintainers choose a repair
- THEN capability-local routing metadata MUST be updated only in the affected
  `openspec/specs/<capability>/capability.toml`
- AND dynamic facet axis/value changes MUST be updated only in the tracked facet registry
