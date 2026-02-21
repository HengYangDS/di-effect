# 03 Architecture and Models: Ecosystem Integrations

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-03.09 Ecosystem Integration and Extensions

Goal: define DolphinDB integration surfaces and extension points for the quant data platform.

### DDB-03.09.01 Official API and connector surfaces

- API families: C++, C#, Java, JavaScript, Python, and R.
- Connectors and endpoints: JDBC connector, ODBC driver, REST API, Web API.
- Visualization: Grafana data sources include a front-end plugin (WebSocket, browser must share network with the database, not maintained since 3.0.1) and a backend plugin (runs on Grafana server and supports Grafana Alerting).
- Data science entry: AI DataLoader for training data access.

Notes:

- Reference the official API and connector index in DDB-90.01.04 in `docs/research/vendors/dolphindb/sections/90_references.md`.
- For Grafana, follow the version guidance in DDB-90.01.04 in `docs/research/vendors/dolphindb/sections/90_references.md`.

### DDB-03.09.02 Integration surfaces

- Data ingest and export: batch files, API pulls, CDC, and object storage interchange.
- Streaming and messaging: event feeds and stream subscriptions for hot path delivery.
- Query access: JDBC, ODBC, REST, and Web API services for research and downstream systems.
- SDK access: Python and Java APIs for batch analytics and orchestration.
- Operations: monitoring, audit exports, and integration with runbook tooling.

Notes:

- Align SLAs and acceptance targets with DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md` and GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`.
- Evidence pack coverage should follow DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md` and GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`.

### DDB-03.09.03 Plugin catalog coverage

The plugin catalog is the primary extension surface. Use it to integrate external stores, file formats, and streaming systems.

| Category                | Example plugins                                     | Typical use in platform        | Notes                                                                                        |
| ----------------------- | --------------------------------------------------- | ------------------------------ | -------------------------------------------------------------------------------------------- |
| Data import and export  | HBase, HDFS, Kdb+, MongoDB, MySQL, ODBC, OPC, OPCUA | upstream data sources          | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |
| Message queue           | Kafka, MQTT, ZeroMQ                                 | streaming ingress and egress   | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |
| Network                 | HttpClient                                          | API pulls and push integration | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |
| Cloud storage           | AWS                                                 | cold archive and bulk exchange | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |
| Machine learning        | xgboost                                             | model inference and training   | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |
| Extension               | Py                                                  | Python integration             | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |
| Formats and compression | Arrow, Feather, HDF5, mat, Parquet, Zip, Zlib       | file interchange               | Catalog list in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`. |

The catalog includes additional specialized plugins beyond this list. Use DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` as the authoritative index.

Notes:

- Confirm catalog scope and versions per DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- Track plugin choices in the evidence pack and release notes; map to DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md` and GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`.

### DDB-03.09.04 Plugin operations and lifecycle

- Use `listRemotePlugins` to list available plugins and versions from the remote catalog.
- Use `installPlugin` to download the shared library and plugin description file into the plugin directory.
- `installPlugin` returns the full path of the plugin description file required by `loadPlugin`.
- Use `loadPlugin` to load a plugin from a description file or by plugin name where supported.
- Use the Web client plugin management UI to keep versions consistent across nodes.
- Record plugin versions and node coverage in the evidence pack per DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`.

Notes:

- Plugin operations references live in DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`.
- Validate compatibility per DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- Plugin version branches must match the DolphinDB server version, and the same alignment is required when loading plugins.
- `listRemotePlugins` results depend on server version and OS; document the discovery outputs in the evidence pack.
- `listRemotePlugins` and `installPlugin` accept `pluginServerAddr` and recommend `plugins.dolphindb.com/plugins` as the plugin catalog endpoint.

### DDB-03.09.05 Integration control map

| Surface           | Primary use case                 | Evidence and governance                                                                                                                                                |
| ----------------- | -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Streaming ingress | L1 hot path and patch feeds      | DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`; GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`    |
| Batch ingest      | L2/L3 backfill and PIT           | GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`; GOV-07.02 in `docs/research/platform/governance/sections/07_reconciliation_pipeline.md` |
| Query and API     | research and downstream delivery | GOV-06.02 in `docs/research/platform/governance/sections/06_sla_contracts.md`; DDB-11.09 in `docs/research/vendors/dolphindb/sections/11_service_interfaces.md`        |
| Export            | archives and external analytics  | GOV-07.05 in `docs/research/platform/governance/sections/07_export_compliance.md`; GOV-09.06 in `docs/research/platform/governance/sections/09_security_baseline.md`   |

### DDB-03.09.06 Integration validation checklist

| Integration area | Validation focus                         | Evidence references                                                                                                                                                    |
| ---------------- | ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Streaming ingest | P99 latency, watermark lag, backpressure | DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`; GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`    |
| Batch ingest     | replay window, PIT reconciliation        | GOV-07.02 in `docs/research/platform/governance/sections/07_reconciliation_pipeline.md`; GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` |
| Query and API    | concurrency limits, timeout policy       | GOV-06.02 in `docs/research/platform/governance/sections/06_sla_contracts.md`; DDB-11.09 in `docs/research/vendors/dolphindb/sections/11_service_interfaces.md`        |
| Plugins and UDFs | compatibility, rollback, audit coverage  | DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`; DDB-16.04 in `docs/research/vendors/dolphindb/sections/16_script_versioning.md`           |
| Export           | security baseline, export compliance     | GOV-07.05 in `docs/research/platform/governance/sections/07_export_compliance.md`; GOV-09.06 in `docs/research/platform/governance/sections/09_security_baseline.md`   |

### DDB-03.09.07 Plugin inventory starter

Use this list as the initial P0 and P1 plugin candidates for a quant data platform. Replace with the approved list after `listRemotePlugins` and environment validation.

| Priority | Plugin     | Use case                       | Criticality | Evidence reference                                                          |
| -------- | ---------- | ------------------------------ | ----------- | --------------------------------------------------------------------------- |
| P0       | Kafka      | hot path feed integration      | high        | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P0       | Parquet    | file interchange and archive   | medium      | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P0       | ODBC       | RDBMS source and export        | medium      | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P1       | Kdb+       | upstream feed adapter          | high        | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P1       | AWS        | cold storage sync              | medium      | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P1       | Arrow      | analytics interchange          | medium      | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P1       | HttpClient | API pulls and push integration | medium      | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |
| P1       | Py         | Python integration             | high        | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md` |

Notes:

- Capture plugin compatibility in DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- Map plugin rollout evidence to DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md` and GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`.
- Document the `listRemotePlugins` output and catalog endpoint for traceability.

### DDB-03.09.08 Integration ownership and audit

| Area                       | Owner         | Evidence                                                                          |
| -------------------------- | ------------- | --------------------------------------------------------------------------------- |
| Plugin registry            | platform ops  | DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`       |
| Plugin version consistency | platform ops  | DDB-90.01.06 in `docs/research/vendors/dolphindb/sections/90_references.md`       |
| Integration runbooks       | data platform | GOV-03.02 in `docs/research/platform/governance/sections/03_runbook_template.md`  |
| Compliance exports         | security      | GOV-07.05 in `docs/research/platform/governance/sections/07_export_compliance.md` |
