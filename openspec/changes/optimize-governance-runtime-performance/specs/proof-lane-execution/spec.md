# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Governance Proof Lanes Preserve Semantics While Reducing Repeated Work

Governance proof lanes MUST preserve the same governed target scope, diagnostics, and failure
behavior as the uncached serial implementation, and MAY use repo-state cache hits, host-scaled
worker selection, shared per-process policy state, and conservative source prefilters to reduce
repeated runtime work.

#### Scenario: repo-state cache hit skips a stable expensive proof

- GIVEN a proof lane has a repo-state fingerprint that covers its policy inputs, source inputs, and
  output contract
- AND those inputs have not changed since the prior successful run
- WHEN the policy runner evaluates the lane preflight
- THEN it MAY skip the expensive proof command
- AND it MUST report the skip as a cache hit instead of silently omitting the lane
- AND a changed fingerprint MUST force the command to execute again

#### Scenario: host-scaled workers preserve explicit overrides

- GIVEN a file-local proof lane has enough targets to benefit from process chunking
- WHEN no lane-specific worker override is set
- THEN the lane MAY derive worker count from available host CPU and target count
- AND it MUST cap worker count by the lane resource class
- AND an explicit environment override MUST remain authoritative for reproducible sweeps

#### Scenario: conservative prefilter cannot hide a diagnostic

- GIVEN a proof lane applies a whole-file token prefilter before AST or line-level scanning
- WHEN a file lacks every token that can introduce that issue family
- THEN the lane MAY skip the expensive scanner for that file
- BUT if any trigger token is present, the lane MUST run the governed scanner and preserve existing
  diagnostics

### Requirement: Lazy Policy State Remains Import-Light And Analyzer-Visible

TOML-backed policy modules used by proof lanes MUST keep import-time policy loading lazy while still
exposing their lazy module attributes to static analyzers and from-import users.

#### Scenario: importing a policy module does not parse TOML

- GIVEN a TOML-backed policy module declares lazy policy attributes
- WHEN a caller imports the module without reading one of those attributes
- THEN the module MUST NOT parse the policy TOML file
- AND the first attribute access MUST load and cache the policy values for that process

#### Scenario: lazy attributes have static declarations

- GIVEN a lazy policy module declares `_LAZY_POLICY_ATTRIBUTE_NAMES`
- WHEN mypy or ty analyzes a caller that imports one of those module attributes
- THEN the attribute MUST be statically visible to the analyzer
- AND the declaration MUST NOT bind a runtime default that bypasses module `__getattr__`

### Requirement: Changed And Full Target Materialization Avoids Stale Deleted Paths

Changed and full governance target materialization MUST account for deleted paths so removed files
do not force stale file reads, stale diagnostics, or missed cleanup governance.

#### Scenario: deleted source path is represented without stale file reads

- GIVEN a changed scope contains a deleted governed source path
- WHEN policy scoped target files are materialized
- THEN the deleted path MUST remain available to checks that reason about removals
- AND file-content checks MUST NOT try to read the deleted path as an existing file
