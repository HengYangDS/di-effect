# Provider Boundaries Specification

---

## Purpose

Provider adapter boundary contracts across neutral ports.

---

## Requirements

### Requirement: Provider Boundary Isolation

Each work-tracking provider adapter MUST implement the `ControlPlanePort` interface without leaking
provider-specific types across the boundary.

#### Scenario: Provider-specific type leak

- GIVEN a provider adapter returns a provider-specific object
- WHEN the boundary check inspects return types
- THEN a violation MUST be reported

### Requirement: Hosted Tracker Projections Preserve The Shared Task Contract

GitLab and optional compatibility tracker state adapters MUST project generated work-item
descriptions into the shared task-contract fields consumed by opportunity sync and control-plane
planning.

#### Scenario: GitLab issue descriptions project shared contract fields

- GIVEN a GitLab issue description generated from the shared work-item markdown template
- WHEN the adapter loads task state
- THEN the projected task MUST expose `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- AND `scope` and `priority` MAY fall back to description metadata when native labels are absent

#### Scenario: compatibility tracker descriptions project shared contract fields

- GIVEN a compatibility tracker issue description generated from the shared work-item markdown
  template
- WHEN the adapter loads task state
- THEN the projected task MUST expose `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- AND adapter-native ids MAY remain available as supplemental provider metadata

#### Scenario: shared description metadata backfills tracker-native task state fields

- GIVEN a managed GitLab or compatibility tracker item uses the shared work-item markdown template
- WHEN tracker-native labels, tags, or fields omit shared state hints
- THEN adapters MUST parse the shared description metadata through the common description parser
- AND `scope` and `priority` MUST remain recoverable from description metadata
- AND compatibility tracker status fallback MUST also honor the shared description metadata

### Requirement: Adapter Bootstrap Failures Return Neutral State Metadata

Hosted tracker state loading MUST degrade into neutral empty state plus machine-readable error
metadata instead of hard-crashing local-first planning flows.

#### Scenario: state bootstrap failure returns empty state with `state_error_*` metadata

- GIVEN a GitLab or compatibility tracker adapter cannot initialize its client or bootstrap provider
  state
- WHEN task state loading runs
- THEN it MUST return an empty task map
- AND the metadata MUST include `state_error`, `state_error_category`, and provider context for the
  failure
- AND downstream sync planners MUST be able to continue in preview-safe mode

### Requirement: Data Platform Ecosystem Integrations Converge By Mechanism Owner

Quant data-platform ecosystem integrations MUST be classified by integration mechanism and semantic
owner. Optional SDK facts MUST stay in package-local registries and MUST be projected into package
extras, generated requirement groups, plugin manifests, MCP profiles, and tool-stack services
without introducing flat global provider registries or forwarding compatibility surfaces.

#### Scenario: optional SDK facts stay package-local

- GIVEN an integration needs package id, import path, latest supported version, Python floor,
  requirement string, capability labels, or optional-extra name
- WHEN the integration is owned by orchestration, governance, data quality, observability, or AI
- THEN the owning package MUST expose exactly one registry for those static facts
- AND helper modules MUST derive lazy optional dependency probes from that registry
- AND pyproject extras plus generated requirements MUST fail focused drift tests when they diverge

#### Scenario: mechanisms are not flattened into one provider list

- GIVEN the data platform uses external orchestrators, Temporal, Kafka, RabbitMQ, Rx, DataHub,
  OpenLineage, OpenMetadata, Marquez, dbt, Great Expectations, Soda, DolphinDB, DuckDB, ADBC,
  SQLAlchemy, Redis, S3, OSS, HTTP APIs, FTP, SFTP, pandas, Polars, PyArrow, Delta Lake, Dask, Ray,
  OpenTelemetry, Prometheus, OpenAI, LangChain, LlamaIndex, MCP, and CLI plugins
- WHEN maintainers add or update integration support
- THEN orchestration control-plane providers, stream/reactive SDKs, governance/catalog/lineage SDKs,
  transform/quality SDKs, adapter SDKs, network connectors, data-runtime SDKs, telemetry SDKs, AI
  SDKs, MCP configuration, tool-stack services, and CLI plugins MUST remain separate owner
  mechanisms
- AND docs MAY describe the mechanism map but MUST NOT duplicate version facts from owner registries

#### Scenario: network connectors are data-runtime mechanisms

- GIVEN data is ingested from HTTP APIs, FTP drops, or SFTP drops
- WHEN a connector needs transport dependency facts or source/sink metadata semantics
- THEN HTTP API and SFTP package facts MUST be owned by `di-effect-data.runtime.integrations`
- AND FTP MUST be represented as a stdlib network capability without a Python optional dependency
- AND IO specs, connector registration, generated requirements, and metadata policy MUST remain
  derived from the same network source/sink semantics

#### Scenario: connector policy semantics stay single-sourced

- GIVEN a source or sink connector type is supported by data-platform IO
- WHEN source/sink required fields, metadata policy enums, IO specs, or connector registration are
  changed
- THEN the canonical connector type and field semantics MUST be owned by `io.connectors.semantics`
- AND metadata policy MUST consume that semantic registry rather than redeclaring connector-specific
  required fields
- AND object-store registration MUST register the connector kinds from that semantic registry rather
  than maintaining a parallel backend list

#### Scenario: plugins declare extension points

- GIVEN a CLI plugin is scaffolded or discovered
- WHEN its manifest is inspected
- THEN the manifest SHOULD declare `entry_point_group` and `extension_point`
- AND generated plugin scaffolds MUST attach a manifest to the loaded Typer app
- AND plugin discovery MUST report manifest validation errors rather than silently treating
  extension metadata as an import side effect

### Requirement: Transition Packs Expose Provider Membranes

Transition packs MUST expose a provider membrane that distinguishes local
state/advice/proof/evidence closure from provider execution, provider persistence, mutation, and
rollback.

#### Scenario: membrane blocks unsupported provider actions

- GIVEN a current-LTS transition pack is selected
- WHEN its runtime context is projected into a plan, run, or workcell payload
- THEN the payload MUST include provider membrane fields for provider execution, provider
  persistence, mutation, rollback, proof execution, evidence write, Chronicle write, and projection
  publish support
- AND provider execution, provider persistence, mutation, and rollback MUST remain unsupported for
  current Gate A packs

#### Scenario: local filesystem observe/advise does not imply provider execution

- GIVEN a local filesystem advise transaction writes state, advice, evidence, Chronicle, and
  projection artifacts
- WHEN the provider membrane is rendered
- THEN local proof/evidence/Chronicle/projection support MAY be true for the explicit local runtime
  closure
- AND provider execution and provider persistence MUST remain false
- AND state, advice, proof, and evidence refs MUST NOT authorize mutation, rollback, block mode, or
  auto mode

#### Scenario: local filesystem apply does not imply provider execution

- GIVEN a local filesystem apply transaction writes a state snapshot and advice artifact, runs proof
  commands, and writes local evidence
- WHEN the provider membrane is rendered
- THEN state/advice/proof/evidence/Chronicle/projection support MAY be true for the local runtime
  closure
- AND provider execution and provider persistence MUST remain false
- AND state and advice refs MUST NOT authorize mutation, rollback, block mode, or auto mode

### Requirement: Governance Runtime Adapters Expose Bounded Protocol Roles

The governance observe/advise runtime MUST expose distinct adapter roles for state scanning, advice
production, proof running, evidence publishing, Chronicle publishing, and projection publishing.

#### Scenario: adapter refs stay role-specific and bounded

- GIVEN a governance runtime is configured with scanner, advice, proof, evidence, Chronicle, and
  projection adapters
- WHEN an observe or advise run completes
- THEN each adapter role MUST contribute bounded refs under its own role-specific metadata key
- AND those refs MUST be merged into the evidence bundle refs without embedding large adapter
  payloads inline
- AND backend refs MUST identify only the adapter roles that actually produced refs

#### Scenario: advice is not provider execution or mutation

- GIVEN an advice producer returns advice refs for a governance run
- WHEN the outcome is projected
- THEN advice refs MUST be represented as advice refs only
- AND provider execution, provider persistence, mutation, rollback, block mode, and auto mode MUST
  remain unsupported unless a later governed change implements those gates

#### Scenario: adapter methods fail closed

- GIVEN an adapter object is present for a runtime adapter role
- WHEN it does not expose the canonical method or accepted short method for that role
- THEN the runtime MUST return a governance adapter failure
- AND the failure MUST identify the adapter stage and supported method names

### Requirement: Filesystem Governance Advice Emits Bounded Artifacts

Filesystem governance advice producers MUST write bounded local advice artifacts that remain
separate from provider execution, provider persistence, mutation, rollback, block mode, and auto
mode.

#### Scenario: filesystem advice artifact is bounded and non-mutating

- GIVEN a governance runtime is configured with the filesystem advice producer
- WHEN an observe or advise run produces advice
- THEN the advice producer MUST write a JSON artifact with a stable schema version
- AND the artifact MUST include plan, transition, subject, proof, replay command, and evidence refs
  without embedding large evidence payloads inline
- AND the returned advice ref MUST be represented as an advice ref only
- AND provider execution, provider persistence, mutation, rollback, block mode, and auto mode MUST
  remain unsupported

#### Scenario: filesystem advice rows are actionable but non-executing

- GIVEN a filesystem advice artifact is produced from a transition plan and evidence bundle
- WHEN a human or agent inspects its recommendation rows
- THEN each row MUST expose a stable finding id, recommended action, evidence anchor, next command
  when provided by the evidence bundle, risk, confidence, and human-confirmation requirement
- AND row-level actions MUST remain deterministic local advice derived from plan and evidence refs
- AND row-level actions MUST NOT authorize provider execution, provider persistence, mutation,
  rollback, block mode, or auto mode

### Requirement: Framework Role Membranes Use Shared Contract Records

Framework role membranes MUST use a shared versioned contract record before a selected framework is
used as provider, effect handler, compiler target, projection shell, proof tool, or front end, and
terminal selected membrane rows MUST live in a concrete terminal registry module rather than inside
the terminal contract helper.

#### Scenario: framework membrane record validates admission facts

- GIVEN a terminal architecture, proof pack, or provider-boundary slice records a selected framework
  role membrane
- WHEN the membrane is validated
- THEN the record MUST expose a schema version, membrane id, owner domain, owner package, owner ref,
  framework, role, role kind, support status, canonical inputs, runtime outputs, proof obligations,
  fallback path, warm alternate, cold exit substrate, forbidden ownership, deletion test,
  token-budget note, and performance note
- AND `current-lts` support status MUST require explicit promotion evidence refs
- AND unsupported role kinds or support statuses MUST fail validation

#### Scenario: terminal contract consumes canonical membrane type

- GIVEN the terminal architecture contract publishes selected framework membranes
- WHEN those rows are projected or validated
- THEN they MUST use the shared framework membrane contract rather than a terminal-local membrane
  record shape
- AND terminal rows MUST remain target-design until promotion evidence proves current support

#### Scenario: terminal role membrane registry covers selected framework anchors

- GIVEN BP-034 names selected terminal role anchors for proof, delivery, durable transition, data
  ingest, warehouse, metadata, lineage, telemetry, query, compute, carrier, and native hot-path
  mechanisms
- WHEN terminal role membranes are validated
- THEN Pants, Dagger, Temporal, SeaTunnel, DolphinDB, OpenMetadata, OpenLineage, OpenTelemetry,
  Arrow, Parquet, Zarr, Icechunk, Polars, DuckDB, DataFusion, Ibis, SQLGlot, Substrait, and Rust hot
  path MUST have terminal membrane records
- AND each row MUST include a deletion test, warm alternate, cold exit substrate, forbidden
  ownership, proof obligations, and performance note

### Requirement: Framework Selection Uses Retirement Matrix

Provider-boundary governance MUST classify requirements files, config mechanisms, Python
value-object models, and framework dependencies through versioned authority records without turning
provider libraries into semantic authority for repo-owned meaning.

#### Scenario: optional groups do not imply framework admission

- GIVEN `pyproject.toml` lists optional requirement groups for orchestration, governance, database,
  data engineering, quality, AI, or integration compatibility
- WHEN docs, specs, command output, or implementation plans describe framework support
- THEN they MUST distinguish resolver lane, probe, target role, pilot, and current implemented
  support
- AND an optional group entry MUST NOT be treated as selected architecture support without a role
  membrane, deletion target, proof evidence, fallback, warm alternate, and cold exit

#### Scenario: configuration frameworks stay at the edge

- GIVEN a runtime or adapter needs environment, TOML, JSON, `.env`, secret, or settings handling
- WHEN maintainers select a configuration framework or settings library
- THEN repo-owned config precedence, typed contracts, and TOML/JSON/.env loader boundaries MUST
  remain authoritative
- AND Pydantic Settings, dynaconf, YAML loaders, or provider-native config systems MUST stay edge
  providers unless a role membrane proves a narrower need

#### Scenario: quality tools remain probes below repo-owned quality meaning

- GIVEN a data-quality slice evaluates Great Expectations, Soda, Pandera, SQL checks, DolphinDB
  checks, Polars checks, or CEL predicates
- WHEN the slice claims quality support
- THEN `QualityCheckIR`, dataset or feature contracts, thresholds, evidence refs, and Chronicle
  candidate boundaries MUST own quality meaning
- AND external quality tools MUST be probes, projections, or execution handlers rather than semantic
  quality authority

#### Scenario: requirements files are projections

- GIVEN a package-local `requirements.txt`, `.config/requirements/**` file, lockfile, or optional
  proof lane is created or updated
- WHEN maintainers review dependency authority
- THEN the file MUST name or derive from its source authority, such as package metadata,
  `pyproject.toml`, or an owner registry
- AND manually edited requirements versions without a regeneration path MUST be treated as
  retirement candidates

#### Scenario: retirement matrix exposes dependency and config authority records

- GIVEN maintainers need to classify a requirements file, config mechanism, Python value-object
  model, or framework dependency
- WHEN the classification affects selected support, edge provider admission, or retirement posture
- THEN the classification MUST be representable as a versioned dependency/config authority record
- AND requirements projection records MUST name a non-requirements source authority and regeneration
  command
- AND config authority records MUST encode TOML, JSON, YAML, `.env`, `attrs.frozen`, dataclass,
  current Pydantic, or `pydantic-settings` posture without making the provider semantic authority
- AND framework admission records MUST keep the current Pydantic family optional by default,
  `pydantic-settings` edge-only, and Great Expectations plus Soda below repo-owned quality meaning

#### Scenario: dependency and config authority records classify provider posture

- GIVEN maintainers need to classify a requirements file, config mechanism, Python value-object
  model, or framework dependency
- WHEN the classification affects selected support, edge provider admission, or retirement posture
- THEN the classification MUST be representable as a versioned dependency/config authority record
- AND requirements projection records MUST name a non-requirements source authority and regeneration
  command
- AND config authority records MUST encode TOML, JSON, YAML, `.env`, `attrs.frozen`, dataclass,
  current Pydantic, or `pydantic-settings` posture without making the provider semantic authority
- AND framework admission records MUST keep the current Pydantic family optional by default,
  `pydantic-settings` edge-only, and Great Expectations plus Soda below repo-owned quality meaning

### Requirement: Provider Boundary Specifications Stay Formatter-Stable

Provider-boundary specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes provider-boundary spec structure

- GIVEN a live `provider-boundaries` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected provider-boundary specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `provider-boundaries` OpenSpec
  delta before local closeout
