# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Governance Proof Lanes Preserve Semantics While Reducing Repeated Work

Governance proof lanes MUST preserve the same governed target scope, diagnostics, and failure
behavior as the uncached serial implementation, and MAY use repo-state cache hits, host-scaled
worker selection, shared per-process policy state, and conservative source prefilters to reduce
repeated runtime work.

#### Scenario: preflight cache diagnostics expose match predicates

- GIVEN policy preflight cache diagnostics are enabled
- WHEN an entrypoint-bound preflight cache probe cannot resolve the step command or rejects an
  unsupported payload
- THEN it MUST emit a bounded payload diagnostic with cache key, module, reason, payload tokens, and
  command tokens
- WHEN a bound cache predicate evaluates a cache entry
- THEN it MUST emit a bounded match diagnostic with cache path, entry count, key presence, cached
  fingerprint, expected fingerprint, output status, hit status, and reason
- AND these diagnostics MUST NOT change cache-hit semantics
