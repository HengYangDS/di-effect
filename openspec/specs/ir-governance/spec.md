# ir-governance Specification

## Purpose

Intermediate representation structure and digests: deterministic canonical serialization and
content-addressed storage of pipeline IR, so that logically equal payloads have one digest.

---

## Requirements

### Requirement: REQ-IR-002

The system MUST support Rust-backed IR hashing.

#### Scenario: rust-backed-canonical-hash

- **WHEN** `di-effect-ir-canonicalizer` is installed.
- **THEN** `canonicalize_ir` MUST delegate to the Rust engine for performance and consistency.
- **AND** the result MUST match the expected deterministic SHA-256 hash.

### Requirement: Bit-Identical Recursive Sorted Hashing

IR canonicalization MUST use a recursive sorted key strategy for JSON stability. Cross-language
hashing MUST produce bit-identical SHA-256 digests for equivalent logical plans across Python and
Rust.

#### Scenario: Recursive Sorted Hashing Parity

- GIVEN a nested JSON object with non-sorted keys
- WHEN canonicalized by the Rust engine and Python engine
- THEN the output strings MUST have all keys at all levels sorted alphabetically
- AND both SHA-256 digests MUST be identical

### Requirement: Explicit Execution IR Stack

The IR governance model MUST define explicit execution artifacts for the selected target path.

#### Scenario: execution ir is explicit

- GIVEN a pipeline is compiled or exported for execution
- WHEN runtime-ready artifacts are generated
- THEN the execution layer MUST distinguish transition, ingest, warehouse execution, bounded Python
  compute, quality, metadata emission, and service projection artifacts
- AND those artifacts MUST remain downstream from semantic IR rather than replacing it

### Requirement: Substrait Logical Boundary

The target architecture contract of the quant platform MUST declare Substrait as a logical query
artifact only, and DolphinDB execution as DolphinDB-native artifacts; validating the contract MUST
report a target that declares otherwise. No Substrait plan is built: the stored logical query IR
records the SQL steps in the format `sql.steps`.

#### Scenario: substrait remains logical only

- GIVEN the target architecture contract of the quant platform
- WHEN the contract is validated
- THEN a logical query artifact other than `substrait.logical` MUST be reported
- AND a warehouse execution artifact other than the DolphinDB-native one MUST be reported, so that
  no target declares DolphinDB to execute Substrait directly

### Requirement: Selected Framework Role Membranes

Selected framework integrations MUST sit behind explicit role membranes.

#### Scenario: selected framework has role membrane

- GIVEN a framework is selected as a primary, fallback, projection, helper, or compatibility surface
- WHEN the platform records its role in target architecture or implementation planning
- THEN the role record MUST define canonical inputs, generated or runtime outputs, proof
  obligations, fallback path, warm alternate, cold exit substrate, forbidden ownership, and deletion
  test
- AND repo-owned contracts, IR, and evidence MUST remain recoverable if the framework is replaced

#### Scenario: terminal role membrane records include operational admission facts

- GIVEN the terminal architecture contract records a selected framework membrane
- WHEN that membrane is validated
- THEN it MUST include an owner domain, owner package, owner ref, role kind, support status, token
  budget note, performance note, forbidden ownership, and deletion test
- AND `current-lts` support status MUST require explicit promotion evidence refs
- AND target-design membranes MUST NOT be treated as provider execution or backend activation

#### Scenario: terminal overclaim scanning uses canonical text IO

- GIVEN terminal architecture contract helpers scan active documentation for framework overclaims
- WHEN the scanner reads candidate documentation paths
- THEN it MUST use canonical repository text IO helpers
- AND it MUST NOT open-code `Path.read_text(...).splitlines()`

### Requirement: No Wrapper Empire Around Selected Frameworks

Selected framework integrations MUST stay thin around repo-owned artifacts and MUST NOT become local
shadow frameworks for generic platform mechanisms.

#### Scenario: selected framework is integrated through thin membrane

- GIVEN a selected upstream role anchor already covers ingest, workflow, metadata, build, dataframe,
  SQL, scheduler, or protocol mechanics
- WHEN implementation adds repo-owned code around that tool
- THEN the repo code MUST be limited to contracts, IR, lowering, membranes, projections, evidence,
  continuity drills, or proof harnesses
- AND it MUST NOT recreate the upstream tool's generic platform mechanism as a competing local
  framework

### Requirement: Terminal IR Families Are Machine-Readable

The terminal architecture MUST expose the full system, shared, and capability IR taxonomy as
machine-readable contract records rather than prose-only design intent, and the reusable IR-family
record shape MUST live in shared contracts rather than a terminal-local tooling record.

#### Scenario: terminal IR taxonomy covers both rails

- GIVEN terminal architecture contract records are built
- WHEN the IR-family set is validated
- THEN it MUST include `IntentIR`, `SubjectGraphIR`, `PolicyIR`, `OpenSpecChangeIR`, `ProofGraphIR`,
  `TransitionPlanIR`, `RolePlanIR`, `HandoffIR`, `ChronicleFactIR`, `DataSourceIR`, `DatasetIR`,
  `PipelineGraphIR`, `QueryIR`, `ExecutionIR`, `FeatureIR`, `LabelIR`, `TrainingIR`, `ModelIR`,
  `BacktestIR`, `SignalIR`, `PortfolioRiskIR`, `ServiceBoundaryIR`, `CarrierPublicationIR`,
  `NativeHotPathIR`, and `EvidenceIR` equivalents
- AND the set MUST include both system and capability rail records
- AND each IR family MUST name allowed backends and forbidden ownership

#### Scenario: shared IR family record validates reusable taxonomy facts

- GIVEN terminal architecture, proof packs, provider-boundary checks, or capability topology records
  publish IR-family facts
- WHEN an IR-family row is projected or validated
- THEN the row MUST use the shared IR-family contract record
- AND the row MUST expose schema version, family id, rail, ownership description, allowed backends,
  and forbidden ownership
- AND duplicate family ids, missing required ids, unsupported rails, empty ownership, empty allowed
  backends, or empty forbidden ownership MUST fail validation

#### Scenario: query IR remains a bounded relational segment

- GIVEN terminal IR-family records include `QueryIR`
- WHEN allowed backends are inspected
- THEN Ibis, Substrait, SQLGlot, DuckDB, DataFusion, and DolphinDB SQL/script MAY appear as
  `QueryIR` backends
- AND those backends MUST NOT be treated as the universal owner of all terminal IR families

### Requirement: Terminal Implementation Style Audit Is Machine-Readable

The terminal architecture MUST expose DI-Effect implementation style audit facts as machine-readable
contract records before broad style migration work begins, and those records MUST distinguish pure
core, effect-program, provider-handler, generated projection, local deletion, proof closure, and
forbidden coupling obligations.

#### Scenario: terminal style audit covers migration surfaces

- GIVEN terminal architecture contract records are built
- WHEN implementation style audit rows are validated
- THEN the row set MUST cover CLI, runners, services, policy, adapters, and data pipelines
- AND every row MUST name its rail, owner package, owner ref, current risk, and terminal rewrite
- AND every row MUST include pure core, effect-program, provider-handler, generated projection, and
  local mechanism deletion candidates
- AND every row MUST include proof closure and forbidden coupling facts

#### Scenario: shared style audit record validates reusable migration facts

- GIVEN terminal architecture, proof packs, or future style gates publish implementation style audit
  facts
- WHEN a style audit row is projected or validated
- THEN the row MUST use the shared implementation-style audit contract record
- AND duplicate audit ids, missing required ids, missing required surfaces, unsupported rails,
  unsupported surface kinds, empty candidate classes, missing proof closure, or missing forbidden
  coupling MUST fail validation

#### Scenario: audit records do not imply migration completion

- GIVEN a terminal implementation style audit row exists for a surface
- WHEN future migration work selects that surface
- THEN the row MAY guide pure core, effect-program, provider-handler, generated projection,
  deletion, and proof planning
- AND the row MUST NOT be treated as evidence that the surface has already migrated

### Requirement: Terminal Implementation Style Pilots Are Machine-Readable

The terminal architecture MUST expose first-subject DI-Effect implementation style pilot records for
at least one system rail subject and one capability rail subject before broad style migration work
begins. Each record MUST preserve the full BP-034 implementation flow from declaration through
Chronicle fact and MUST distinguish pure core, provider-handler, generated projection, forbidden
coupling, deletion-test, migration-status, and support-claim facts.

#### Scenario: terminal style pilots cover both rails

- GIVEN terminal architecture contract records are built
- WHEN implementation style pilot rows are validated
- THEN the row set MUST include one system rail pilot subject and one capability rail pilot subject
- AND every row MUST name its pilot id, rail, subject ref, owner package, and owner ref
- AND every row MUST include declaration, artifact envelope, typed IR, effect program, injected
  handler environment, result, evidence bundle, and Chronicle fact refs
- AND every row MUST include pure core, provider-handler, generated projection, forbidden coupling,
  deletion test, migration status, and support claim facts

#### Scenario: shared style pilot record validates reusable first-subject facts

- GIVEN terminal architecture, style gates, or migration proof surfaces publish implementation style
  pilot facts
- WHEN a style pilot row is projected or validated
- THEN the row MUST use the shared implementation-style pilot contract record
- AND duplicate pilot ids, missing required ids, missing required rails, unsupported rails, empty
  implementation-flow refs, empty proof refs, unsupported migration status, or unsupported support
  claim MUST fail validation

#### Scenario: pilot records do not imply migration completion

- GIVEN a terminal implementation style pilot row exists for a subject
- WHEN migration work selects that subject
- THEN the row MAY guide declaration, artifact envelope, typed IR, effect program, handler
  environment, result, evidence, Chronicle, deletion, and proof planning
- AND the row MUST NOT be treated as evidence that the subject has already migrated
- AND framework refs in the row MUST remain provider-handler or target refs unless separate
  promotion evidence admits current runtime support

### Requirement: Terminal Implementation Style Examples Are Machine-Readable

The terminal architecture MUST expose DI-Effect implementation style guide examples as
machine-readable contract records. Each example MUST preserve the full implementation flow from
declaration through Chronicle fact and MUST identify allowed edge work, forbidden patterns, proof
refs, deletion tests, and support-claim facts.

#### Scenario: terminal style examples cover parser, adapter, and capability surfaces

- GIVEN terminal architecture contract records are built
- WHEN implementation style example rows are validated
- THEN the row set MUST include CLI, adapter, and data pipeline examples
- AND the row set MUST include system, shared, and capability rail examples
- AND every row MUST name its example id, rail, surface kind, owner package, and owner ref
- AND every row MUST include declaration, artifact envelope, typed IR, effect program, injected
  handler environment, result, evidence bundle, and Chronicle fact refs
- AND every row MUST include allowed edge refs, forbidden patterns, proof refs, deletion test, and
  support claim facts

#### Scenario: shared style example record validates reusable guide facts

- GIVEN terminal architecture, style gates, or future migration docs publish implementation style
  example facts
- WHEN a style example row is projected or validated
- THEN the row MUST use the shared implementation-style example contract record
- AND duplicate example ids, missing required ids, missing required rails, missing required
  surfaces, unsupported rails, unsupported surface kinds, broken implementation flow, empty proof
  refs, empty forbidden patterns, or unsupported support claim MUST fail validation

#### Scenario: examples constrain parser and adapter semantic ownership

- GIVEN a style example row exists for a CLI parser shell or provider adapter
- WHEN future code changes use that example as a style gate
- THEN parser shells MAY own parsing, config projection, and command registry lookup only
- AND provider adapters MAY own SDK payload mapping, credentials, sessions, and provider retry only
- AND parser shells or provider adapters MUST NOT own domain semantics, contract truth, or Chronicle
  facts
- AND style examples MUST NOT be treated as evidence that the represented surface has migrated

### Requirement: Terminal Implementation Style Gates Are Machine-Readable

The terminal architecture MUST expose DI-Effect implementation style gates as machine-readable
contract records. Each gate MUST bind style examples to allowed edge refs, forbidden pattern refs,
enforcement refs, proof-tool refs, negative fixture refs, deletion tests, and support-claim facts.

#### Scenario: terminal style gates cover parser, adapter, and capability boundaries

- GIVEN terminal architecture contract records are built
- WHEN implementation style gate rows are validated
- THEN the row set MUST include CLI parser shell, provider adapter, and data pipeline runtime
  binding gates
- AND every row MUST name its gate id, rail, surface kind, gate mode, owner package, and owner ref
- AND every row MUST include example refs, allowed edge refs, forbidden pattern refs, enforcement
  refs, proof-tool refs, negative fixture refs, deletion test, and support claim facts

#### Scenario: shared style gate record validates reusable policy facts

- GIVEN terminal architecture, style gates, or future proof-lane projections publish implementation
  style gate facts
- WHEN a style gate row is projected or validated
- THEN the row MUST use the shared implementation-style gate contract record
- AND duplicate gate ids, missing required ids, missing required surfaces, unsupported rails,
  unsupported surface kinds, unsupported gate modes, empty enforcement refs, empty proof refs, empty
  negative fixtures, empty forbidden pattern refs, or unsupported support claim MUST fail validation

#### Scenario: style gates stay below semantic authority

- GIVEN a style gate row references a parser shell, provider adapter, or runtime binding surface
- WHEN future policy work activates a concrete lint or proof implementation
- THEN the gate MAY select existing proof tools, boundary checks, and negative fixtures
- AND the gate MUST NOT make parser shells, provider adapters, scheduler DAGs, or provider configs
  semantic authorities
- AND style gates MUST NOT be treated as evidence that every semantic leak is detected as of
  2026-06-06

### Requirement: Terminal Contract Validation Is Executable

Terminal architecture governance MUST provide an executable check for terminal contract records,
bounded agent capsule synchronization, and target-framework overclaim language in active terminal
architecture docs. The check MUST reuse the terminal architecture contract and capsule projection
instead of creating a second registry or prose-only review path.

#### Scenario: terminal contract check validates contract and capsule

- GIVEN a maintainer runs `di-effect repo check governance terminal-contract`
- WHEN the terminal architecture contract and agent capsule are valid
- THEN the check MUST pass without requiring provider execution, backend activation, or generated
  capsule truth
- AND validation MUST fail when the terminal contract, capsule support claim, terminal flow, or
  capsule row counts drift

#### Scenario: terminal contract check rejects framework overclaim wording

- GIVEN active terminal architecture docs mention a target-design framework membrane such as Pants,
  Dagger, Zarr, Ibis, DataFusion, DolphinDB, or Rust
- WHEN the text describes that framework with current-support wording without an explicit
  target-design or not-current qualifier
- THEN the terminal contract check MUST report an issue
- AND the check MUST NOT require the framework to be installed or imported
