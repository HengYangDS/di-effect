# Delta for provider-boundaries

---

## ADDED Requirements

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
