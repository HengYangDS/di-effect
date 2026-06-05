# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Core Runtime Type Surfaces Stay Ty-Clean

Core runtime helpers targeted by repository type proof lanes MUST express runtime narrowing and
cache generic parameters directly so upgraded `ty` diagnostics do not require local suppressions.

#### Scenario: core type proof accepts runtime narrowing and cache generics

- GIVEN `di-effect repo check quality ty packages/di-effect-core` evaluates computation validation
  and injector cache helpers
- WHEN primitive dependency warning branches access target type metadata and global cache slots use
  `cachetools.TTLCache`
- THEN the implementation MUST guard target metadata access with an explicit runtime type check
- AND the TTL cache field MUST declare key, value, and timer parameter types matching stored objects
- AND the proof MUST pass without suppressing `ty` diagnostics or changing cache behavior
