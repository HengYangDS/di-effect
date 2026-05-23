# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Governance Proof Lanes Preserve Semantics While Reducing Repeated Work

Governance proof lanes MUST preserve the same governed target scope, diagnostics, and failure
behavior as the uncached serial implementation, and MAY use repo-state cache hits, host-scaled
worker selection, shared per-process policy state, and conservative source prefilters to reduce
repeated runtime work.

#### Scenario: preflight cache diagnostics expose cache load predicates

- GIVEN policy preflight cache diagnostics are enabled
- WHEN a bound cache predicate evaluates a standard fingerprint-cache payload
- THEN its bounded match diagnostic MUST include the cache load reason, persisted cache payload
  version, expected cache payload version, cache path, entry count, key presence, cached
  fingerprint, expected fingerprint, output status, hit status, and match reason
- AND cache load reasons MUST distinguish unavailable files, unreadable payloads, schema version
  mismatches, non-mapping entry payloads, and valid payloads
- AND these diagnostics MUST NOT change cache-hit semantics

#### Scenario: entrypoint preflight probes use the default root cache path

- GIVEN an entrypoint-bound preflight cache probe has no cache path environment override
- AND the standard cache payload exists at the binding's default path under the repository root
- WHEN the probe's cache key and fingerprint match
- THEN the preflight probe MUST treat that default root-relative cache file as authoritative
