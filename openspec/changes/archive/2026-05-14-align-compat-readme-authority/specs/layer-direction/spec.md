# Spec

---

## MODIFIED Requirements

### Requirement: Governed Compatibility Capabilities Use One Canonical Authority

Governed compatibility capabilities MUST bind to one canonical authority and MUST call that owner
surface directly instead of introducing second shared passthrough wrappers.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed compatibility capability is registered to a canonical owner such as
  `di_effect_foundation.packaging.metadata.entry_points` or
  `di_effect_core.concurrency.asyncio.to_thread`
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged

#### Scenario: governed package metadata reuses the canonical owner package

- GIVEN the tracked compatibility-authority policy assigns raw provider dependencies for one
  governed compatibility capability to its canonical owner package
- WHEN another governed package declares Python dependencies for that capability
- THEN it MUST depend on the canonical owner package instead of the raw provider dependency directly
- AND only the authority owner package MAY declare that raw provider dependency in governed package
  metadata

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical compatibility authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist

#### Scenario: explicit exception kinds remain tracked and single-valued

- GIVEN a governed compatibility capability is classified as `stdlib_same_name` or `local_shim` in
  the tracked policy
- WHEN maintainers evaluate helper ownership for that capability
- THEN the tracked authority policy MUST classify it as `stdlib_same_name` or `local_shim`
- AND the capability MUST still resolve to exactly one canonical owner contract

#### Scenario: compat package README mirrors the portability authority

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares canonical modules under
  the `di_effect_foundation` namespace
- WHEN maintainers update the human-readable canonical module list in
  `packages/di-effect-foundation/README.md`
- THEN the README list MUST mirror the tracked portability authority policy
- AND the README MUST NOT introduce compatibility modules, aliases, or package-root exports that are
  absent from the tracked policy
