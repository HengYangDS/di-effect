# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Governed Compatibility Capabilities Use One Canonical Authority

Governed compatibility capabilities MUST bind to one canonical authority and MUST call that owner
surface directly instead of introducing second shared passthrough wrappers.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed compatibility capability is registered to a canonical owner such as
  `di_effect_compat.metadata.entry_points` or `di_effect_core.concurrency.asyncio.to_thread`
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged

#### Scenario: explicit exception kinds remain tracked and single-valued

- GIVEN a governed compatibility capability relies on a stdlib-same-name backport or one approved
  local shim
- WHEN maintainers register or review that capability
- THEN the tracked authority policy MUST classify it as `stdlib_same_name` or `local_shim`
- AND the capability MUST still resolve to exactly one canonical owner contract
