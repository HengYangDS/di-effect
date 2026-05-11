# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Command-Plane Check Bindings Use Canonical Module Entrypoints

Registered proof and governance check commands MUST bind through the canonical module `main`
declaration unless a non-check command explicitly owns a different callable surface. The
command-plane registry MUST NOT retain `CLI_CHECK` callable-attribute overrides as compatibility
residue for issue-check declarations.

#### Scenario: registry defaults issue checks to module main

- GIVEN a governed check module exposes its canonical command declaration as `main`
- WHEN the command-plane catalog or a registry extension declares that check as a callable command
- THEN the effective callable attribute MUST resolve to `main`
- AND the registry entry MUST NOT carry a per-command or extension-default `CLI_CHECK` override

#### Scenario: root issue family stays on the same command surface

- GIVEN root-issue and scoped issue-check declarations are registered in the command-plane catalog
- WHEN registry tests inspect their callable bindings
- THEN those specs MUST bind to `main`
- AND no parallel `CLI_CHECK` binding surface MAY remain as active registry truth

#### Scenario: governance reads command identity from the registry model

- GIVEN a governance check needs to prove that required commands remain registered
- WHEN the command-plane manifest represents command identity as path arrays
- THEN the check MUST validate the loaded command-plane spec or lookup projection
- AND it MUST NOT require extension JSON to duplicate dotted command ids solely for text scanning

### Requirement: Typer Command Entrypoints Use Canonical App-Main Bindings

Typer command modules that expose a public `main` entrypoint MUST bind that entrypoint through the
canonical app-main factory instead of retaining local wrapper functions that only forward `argv`.

#### Scenario: Typer app main is bound directly

- GIVEN a command module owns a Typer `app`
- WHEN it exposes the command-plane `main` entrypoint
- THEN `main` MUST be the canonical app-main binding for that app
- AND the module MUST NOT retain a local wrapper function whose only behavior is forwarding `argv`

#### Scenario: wrapper copies are rejected by shape governance

- GIVEN convergence-shape governance scans command modules
- WHEN it finds a local Typer `main(argv)` wrapper that only calls the canonical app-main helper
- THEN it MUST count the wrapper as entrypoint residue
- AND strict convergence-shape MUST fail until the module uses the direct app-main binding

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

#### Scenario: proof text reads use the canonical boundary

- GIVEN a proof lane needs both whole-text and line views of a governed file
- WHEN it reads that file during a governance run
- THEN it MUST use the canonical text IO boundary that returns the text and split lines together
- AND it MUST NOT open-code `Path.read_text(...).splitlines()` inside the proof lane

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
