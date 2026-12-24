---
subject: di-effect:research:dolphindb-ecosystem
role: research
state: canonical
relations:
  part_of: README.md
---

# DolphinDB Ecosystem on 3.00 and Later

- **Last Updated**: 2026-12-24
- **Status**: Promoted in part: task 7.1 of the Change `tooling-core-runtime-convergence` took up
  the image recommendation (R2) on 2026-11-16; the Change `dolphindb-adapter-repairs` took up the
  adapter recommendations (R3) on 2026-11-30, with a script's inputs uploaded as session variables
  in place of the two forms that R3 names (the Change's tasks do not name this study for R2); R4
  and R5 are not taken up. R1 holds in the lock (client `3.0.6.2`) without a record or Change that
  cites this study for it
- **Research class**: vendor evaluation
- **Source corpus**: vendor documentation and release notes read 2026-11-15, PyPI and Docker Hub
  package pages, three local container trials (server 3.00.6, client 3.0.6.0/3.0.6.2), one run of
  the adapter's runner (server 3.00.5, client 3.0.6.2), the repository's DolphinDB adapter,
  data-package connectors and quant example, and the earlier `dolphindb-evaluation.md` dossier.
- **Normative status**: none; the owner decides and records. Nothing here approves production use.
- **Confidence**: medium-high for verified vendor facts; low for licence terms, the full edition
  comparison and benchmark numbers.

## Question

What should the kit support and prove on DolphinDB 3.00 and later — client version, image tag
policy, adapter API paths, examples — and which of the adapter's current rules are defective against
the vendor's documented client and server behaviour?

## Non-Goals

- No decision on production adoption, edition purchase, or a storage architecture; the earlier
  dossier's POC evidence pack remains the gate for those.
- No study of a consumer outside this repository; the findings name this repository's adapter,
  connectors and example only.
- No performance benchmark program; the timings here are single local runs and support no claim.
- No evaluation of DolphinDB's AI agent runtime (DolphinX), FeatureDB, pricing libraries or
  backtesting products beyond whether the kit should touch them.

## Evidence Inventory

Every row names the page it rests on, the version or date that page prints, and the day it was read
here (2026-11-15). A row marked "snippet only" was seen in a search result and not opened; no URL is
given for it.

| #   | Publisher  | URL                                                                                                      | Stated version/date                                                  | Read       | Class          |
| --- | ---------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ---------- | -------------- |
| S1  | DolphinDB  | <https://docs.dolphindb.com/en/ReleaseNotes/server/3_00_6.html>                                          | 3.00.6, Release Date 2026-07-09; patches .1–.4 tagged, undated       | 2026-11-15 | Fact           |
| S2  | DolphinDB  | <https://docs.dolphindb.com/en/3.00.5/ReleaseNotes/server/server_3_00_5.html>                            | 3.00.5, 2026-02-11, Compatibility Level 1 with 3.00.4                | 2026-11-15 | Fact           |
| S3  | DolphinDB  | <https://docs.dolphindb.com/en/ReleaseNotes/server/server_3.00.0.html>                                   | 3.00.0, 2024-04-03, Level 2 with 2.00.11 & 1.30.23                   | 2026-11-15 | Fact           |
| S4  | DolphinDB  | snippet only — 3.00.1–3.00.4 release-note pages not opened                                               | 2024-06-30, 2024-10-20, 2025-05-19, 2025-09-05 (from search results) | 2026-11-15 | Fact (snippet) |
| S5  | DolphinDB  | <https://docs.dolphindb.com/en/ReleaseNotes/compatibility/compatibility_levels.html>                     | undated; Level 1–5 definitions                                       | 2026-11-15 | Fact           |
| S6  | DolphinDB  | <https://docs.dolphindb.com/en/ReleaseNotes/compatibility/server_3_00_6.html>                            | undated; page build id 2026-11-13                                    | 2026-11-15 | Fact           |
| S7  | DolphinDB  | <https://docs.dolphindb.com/en/ReleaseNotes/server/server_rn.html>                                       | undated; lists 3.00.0–3.00.6 only                                    | 2026-11-15 | Fact           |
| S8  | DolphinDB  | <https://dolphindb.com/news/detail/242>                                                                  | 2026-07-13                                                           | 2026-11-15 | Fact           |
| S9  | PyPI       | <https://pypi.org/pypi/dolphindb/json>                                                                   | latest 3.0.6.2, uploaded 2026-11-09                                  | 2026-11-15 | Fact           |
| S10 | Docker Hub | <https://hub.docker.com/v2/repositories/dolphindb/dolphindb/tags> (and `/tags/v3.00.6.4`)                | tag list read; v3.00.6.4 pushed 2026-11-12, v3.00.6 2026-07-09       | 2026-11-15 | Fact           |
| S11 | DolphinDB  | <https://docs.dolphindb.com/en/3.00.5/Tutorials/standalone_deployment.html>                              | community: 2 nodes, 2 cores, 8 GB per node; port 8848                | 2026-11-15 | Fact           |
| S12 | DolphinDB  | <https://docs.dolphindb.cn/zh/tutorials/standalone_server.html>                                          | community 8 GB, 20 years; port 8848; build id 2026-11-12             | 2026-11-15 | Fact           |
| S13 | DolphinDB  | <https://docs.dolphindb.com/en/Functions/l/license.html>                                                 | undated; trial example 128 nodes / 512 GB / 128 cores                | 2026-11-15 | Fact           |
| S14 | DolphinDB  | <https://docs.dolphindb.com/en/Database/limits.html>                                                     | undated; no edition numbers                                          | 2026-11-15 | Fact           |
| S15 | DolphinDB  | <https://docs.dolphindb.com/en/Database/Multi-Model%20Database/multi_model_database.html>                | undated; seven engines                                               | 2026-11-15 | Fact           |
| S15 | DolphinDB  | <https://docs.dolphindb.com/en/Database/Catalog.html>                                                    | undated; "DolphinDB 3.0 has introduced the catalog"                  | 2026-11-15 | Fact           |
| S15 | DolphinDB  | <https://docs.dolphindb.com/en/Database/DatabaseandDistributedComputing/storage_compute_separation.html> | undated; compute groups "Version 3.00.2"                             | 2026-11-15 | Fact           |
| S15 | DolphinDB  | <https://docs.dolphindb.com/en/Database/DatabaseandDistributedComputing/high_availability.html>          | undated; ≥3 controllers                                              | 2026-11-15 | Fact           |
| S15 | DolphinDB  | <https://docs.dolphindb.com/en/3.00.5/Tutorials/multi_machine_cluster_deployment.html>                   | undated; community node limit exceeded                               | 2026-11-15 | Fact           |
| S15 | DolphinDB  | <https://docs.dolphindb.com/en/Tutorials/ha_cluster_deployment.html>                                     | undated; enterprise licence required                                 | 2026-11-15 | Fact           |
| S16 | DolphinDB  | <https://docs.dolphindb.com/en/pydoc/BasicOperations/Session/Constructor.html>                           | undated; API 3.0.6.x constructor                                     | 2026-11-15 | Fact           |
| S16 | DolphinDB  | <https://docs.dolphindb.com/en/pydoc/BasicOperations/Session/Connect.html>                               | undated; connect parameters                                          | 2026-11-15 | Fact           |
| S16 | DolphinDB  | <https://docs.dolphindb.com/en/pydoc/AdvancedOperations/WriteOptions/WriteOptions.html>                  | undated; write paths                                                 | 2026-11-15 | Fact           |
| S16 | DolphinDB  | <https://docs.dolphindb.com/en/pydoc/QuickStart/Install.html>                                            | undated; Python 3.8–3.13 table                                       | 2026-11-15 | Fact           |
| S16 | DolphinDB  | <https://docs.dolphindb.com/en/pydoc/ReleaseNotes/3_0_6.html>                                            | API 3.0.6.0–3.0.6.2 entries, undated                                 | 2026-11-15 | Fact           |
| S17 | DolphinDB  | <https://docs.dolphindb.com/en/API/rest_api.html>                                                        | undated; requires server 2.00.14/3.00.2+                             | 2026-11-15 | Fact           |
| S17 | DolphinDB  | <https://docs.dolphindb.com/en/API/Json.html>                                                            | undated; `resultCode` 0/1, 100,000-record cap                        | 2026-11-15 | Fact           |
| S18 | DolphinDB  | <https://docs.dolphindb.com/en/Plugins/chap_plugin.html>                                                 | undated; 46 plugins, no versions                                     | 2026-11-15 | Fact           |
| S18 | DolphinDB  | <https://docs.dolphindb.com/en/Plugins/ddb_plugin.html>                                                  | undated; load-by-name since 2.00.11/1.30.23                          | 2026-11-15 | Fact           |
| S18 | DolphinDB  | <https://docs.dolphindb.com/en/Functions/l/listRemotePlugins.html>                                       | undated; repository columns                                          | 2026-11-15 | Fact           |
| S19 | DolphinDB  | <https://docs.dolphindb.com/en/Tutorials/monitoring_with_prometheus.html>                                | undated; `/metrics` on each node port                                | 2026-11-15 | Fact           |
| S19 | DolphinDB  | <https://docs.dolphindb.com/en/Maintenance/PerformanceMonitoring.html>                                   | undated; `perfMonitoring`, getPerf etc.                              | 2026-11-15 | Fact           |
| S19 | DolphinDB  | <https://docs.dolphindb.com/en/Maintenance/ScheduleJobs.html>                                            | undated; scheduleJob examples                                        | 2026-11-15 | Fact           |
| S19 | DolphinDB  | <https://docs.dolphindb.com/en/Functions/g/getAuditLog.html>                                             | undated; audit columns and opType list                               | 2026-11-15 | Fact           |
| S20 | DolphinDB  | <https://docs.dolphindb.com/en/Tutorials/factor_computation.html>                                        | undated; wide-TSDB recommendation                                    | 2026-11-15 | Fact           |
| S20 | DolphinDB  | <https://docs.dolphindb.com/en/orca/orca.html>                                                           | undated; server-side DStream layer                                   | 2026-11-15 | Fact           |
| S20 | DolphinDB  | <https://docs.dolphindb.com/en/API/grafana_datasource.html>                                              | undated; v1 unmaintained after 3.0.1                                 | 2026-11-15 | Fact           |
| S20 | DolphinDB  | <https://docs.dolphindb.com/en/API/chap_api.html>                                                        | undated; client index, no Go/Rust                                    | 2026-11-15 | Fact           |
| S21 | GitHub     | <https://raw.githubusercontent.com/dolphindb/release/master/2.00/README.md>                              | stops at 2.00.10, "no longer maintained" from 2.00.11                | 2026-11-15 | Fact           |
| S21 | GitHub     | <https://api.github.com/repos/dolphindb/airflow-provider-dolphindb>                                      | created 2023-08-09, last push 2023-11-24                             | 2026-11-15 | Fact           |
| S21 | GitHub     | <https://api.github.com/repos/dolphindb/datax-writer>                                                    | last push 2025-04-15                                                 | 2026-11-15 | Fact           |
| S21 | GitHub     | <https://api.github.com/repos/dolphindb/datax-reader>                                                    | last push 2024-08-16                                                 | 2026-11-15 | Fact           |
| S22 | Run        | not a web source: trials E1–E3 and run E4, listed under Runs                                             | 2026-11-15                                                           | 2026-11-15 | Run            |
| S23 | Repository | not a web source: this repository's code as of commit `f5eb2f4a6`                                        | 2026-11-15                                                           | 2026-11-15 | Fact           |

## Findings

Facts say what a source states or what a trial showed. Inferences are mine.

### Releases, versions and dates

| Label     | Finding                                                                                                                                                                                                                                                            | Notes        |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------ |
| Fact      | The 3.00 line runs 3.00.0 (2024-04-03) through 3.00.6 (2026-07-09), with patches 3.00.6.1–3.00.6.4 tagged inside the 3.00.6 note and no per-patch dates published.                                                                                                 | S1, S4       |
| Fact      | Patch releases exist for every minor: 3.00.6.2 fixed `subscribeTable` between 2.00.18/3.00.5+ and 2.00.17/3.00.4− nodes (S1). The 3.00.4.3 upgrade fix rests on a search snippet only (S4) — unverified.                                                           | S1, S4       |
| Fact      | The vendor publishes 2.00.19 in the same announcement as 3.00.6 (2026-07-13); features tagged `[V3.0]` are "available exclusively in DolphinDB 3.00.6".                                                                                                            | S8           |
| Fact      | The current docs site lists only 3.00.x server release notes; 2.00 notes live under older version trees (2.00.16).                                                                                                                                                 | S7           |
| Fact      | The images published are `v3.00.6` (2026-07-09; linux/amd64 and linux/arm64) and `v3.00.6.4` (2026-11-12; linux/amd64 only). `v3.00.5` has both architectures. Twelve of 118 tags carry arm64.                                                                     | S10          |
| Fact      | The newest server version today is 3.00.6 with patches to 3.00.6.4; the newest client is 3.0.6.2 (2026-11-09). Client and server version numbers do not share a format (`3.0.6.2` vs `3.00.6.4`).                                                                  | S1, S9       |
| Fact      | The `dolphindb/dolphindb` image runs as a single node by default: `localSite=localhost:8848:local8848`, `mode=single`, `maxMemSize=32`, `maxConnections=512`, `workerNum=4`; entrypoint `./dolphindb -console 0 -stdoutLog true -home data -script dolphindb.dos`. | S22          |
| Inference | No vendor page states a long-term-support line, an end-of-support date, or which of 2.00/3.00 is "the stable line"; 2.00 continues in parallel and keeps receiving fixes (2.00.19 in 2026-07). The kit must not claim an LTS basis.                                | S5, S7, S8   |
| Inference | 3.00.6.4 is the newest server, but it is amd64-only and its own release-note page gives no date. For an arm64 test host the newest dual-architecture tag is `v3.00.6`.                                                                                             | S1, S10, S22 |

```mermaid
flowchart LR
  A["server 3.00.0<br/>2024-04-03"] --> B["3.00.3<br/>2025-05-19"]
  B --> C["3.00.5<br/>2026-02-11<br/>image v3.00.5<br/>amd64 + arm64"]
  C --> D["3.00.6<br/>2026-07-09<br/>image v3.00.6<br/>amd64 + arm64"];
  D --> E["3.00.6.4<br/>image 2026-11-12<br/>amd64 only<br/>no dated note"]
  P["client 3.0.6.2<br/>PyPI 2026-11-09"] -. pins.-> D
  Q["repository since 2026-11-16<br/>v3.00.6 + 3.0.6.2"] -. pins.-> D
  R["kit recommendation<br/>v3.00.6 + 3.0.6.2"] -.-> D
```

### Editions and licence

| Label     | Finding                                                                                                                                                                                                                                                               | Notes                      |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| Fact      | The community server needs no licence application: the package ships `dolphindb.lic`; the zh tutorial says the packaged community trial licence caps a single node at 8 GB for 20 years, and the en tutorial says "up to 2 nodes, 2 CPU cores and 8 GB RAM per node". | S11, S12                   |
| Fact      | The licence the `v3.00.6` image ships reports `authorization='free'`, `clientName='Trial Users'`, `maxNodes=3`, `maxCoresPerNode=2`, `maxMemoryPerNode=8`, `expiration=2042-01-01`, `productKey='DOLPHIN'`, and no modules.                                           | S22                        |
| Fact      | The multi-machine and HA cluster tutorials state their sample clusters exceed the Community Edition node limit and require an enterprise licence.                                                                                                                     | S15 (deployment tutorials) |
| Fact      | The Python client wheel's `LICENSE` file is Apache License 2.0 ("Copyright 2016-2026 DolphinDB, Inc.").                                                                                                                                                               | S9, S22                    |
| Fact      | The Docker Hub repository description states no licence terms for the image.                                                                                                                                                                                          | S10                        |
| Inference | One CI server with the shipped licence sits inside the community envelope (one node, 2 cores, 8 GB). No read page states a time limit or bars CI use, and none grants image redistribution, so the kit pulls and never re-publishes.                                  | S11, S12, S22              |
| Inference | Memory above 8 GB in a test needs an enterprise or trial licence; the kit's tests never need that.                                                                                                                                                                    | S11, S13                   |

### Server architecture in 3.00

| Label     | Finding                                                                                                                                                                                                                                           | Notes    |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| Fact      | Seven storage engines exist, each database bound to one: OLAP (bulk analytics), TSDB (most time-series work), PKEY (real-time updates, CDC), IMOLTP (in-memory OLTP), VectorDB, TextDB, IOT.                                                      | S15      |
| Fact      | Catalog (3.0, DFS only) gives `<catalog>.<schema>.<table>` naming with SQL `create/alter/drop/update/delete/select`; existing `dfs://` databases are attached with `createSchema`.                                                                | S15      |
| Fact      | Compute groups (3.00.2) let compute nodes cache OLAP/TSDB/PKEY data; cache misses were 42× slower than data-node queries in the vendor's test.                                                                                                    | S15      |
| Fact      | High availability: at least 3 Raft controllers, `dfsReplicationFactor > 1` ("2 is recommended"); streaming HA uses Raft Learner and needs multi-cluster configuration.                                                                            | S15      |
| Fact      | Streaming: ten engine kinds (time-series family, reactive state and variants, cross-sectional, session window, anomaly detection, rule), join engines, CEP, and Orca (server-side declarative layer).                                             | S19, S20 |
| Fact      | Scheduled jobs use `scheduleJob` with `'D'/'W'/'M'` frequency and persist in the node; audit is queried with `getAuditLog` (opType list includes DDL, SQL_UPDATE, SQL_DELETE, UPSERT, APPEND) and ACL events have a separate function.            | S19      |
| Fact      | 3.00.6 adds `createAccessToken`/`revokeAccessToken`/`listAccessTokens`, `createStatusEngine`, Arrow IPC upload, and deprecates the legacy changelog stream family; `[HINT_SNAPSHOT]` now errors.                                                  | S1, S6   |
| Inference | For the kit none of the distributed features matter: tests use one standalone node, `dfs://` names, and plain tables. Catalog, compute groups, HA and multi-cluster are out of test scope and belong to a production design the kit does not own. | S15, S22 |

### Programming surface and what a script returns

| Label     | Finding                                                                                                                                                                                                                                                                                                                     | Notes    |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| Fact      | The Python API's `run` returns `None` for a script whose last statement is an assignment, a `def`, a `share`, an `undef`, or any call that returns void; it returns the last expression's value otherwise (a table becomes a DataFrame, `tableInsert` returns the row count).                                               | S22      |
| Fact      | `Session.runScript` and `Session.runStream` do not exist in client 3.0.6.2; the vendor surface is `run`, `runFile`, `upload`, `table`, `loadTable`, `subscribe`, `runFile` opens the file on the client.                                                                                                                    | S16, S22 |
| Fact      | `run(script, *args)` treats extra arguments as a function name plus arguments (`run("f", 1)`) and fails with "Can't recognize function name" when the first argument is a script and the second a dict.                                                                                                                     | S22      |
| Fact      | Server errors surface as `RuntimeError("Server Response: '…' script: …")`; a `throw` returns the message text.                                                                                                                                                                                                              | S22      |
| Fact      | The Python Parser runs on the server ("Based on Python 3.10", "still in the Alpha trial phase"); the session selects it with `parser="python"`, and `python=True` is deprecated as of API 3.0.3.0.                                                                                                                          | S16, S20 |
| Fact      | In trial E1, sessions created with `parser="python"` or `parser="kdb"` returned `connect() == False`; the server log shows `NameError: name 'login' is not defined`.                                                                                                                                                        | S22      |
| Fact      | In trial E1, `run` with a script and a dict failed with "Failed to read response header from the socket"; every later call on that session failed because the connection was closed, while the session's `isClosed` still reported `False`.                                                                                 | S22      |
| Fact      | In run E4, through the product's own runner, a script that assigns a value and returns nothing made `run_dolphindb_script` raise "DolphinDB did not return a result", and a call with a parameter mapping that is not empty failed with "Failed to read response header", after which the session refused every later call. | S22      |
| Inference | The runner's rule "a script must return a value" contradicts normal DDL: the vendor treats `None` as success, so a successful `dropTable` or `undef` becomes a failure, and authors append artificial expressions such as `defined([...], DEF)`.                                                                            | S22, S23 |

### Clients

| Label | Finding                                                                                                                                                                                                                                                                                                                                              | Notes    |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| Fact  | The Python client 3.0.6.2 (2026-11-09) ships cp38–cp314 wheels for macOS x86_64 and arm64, manylinux_2_17 (aarch64/x86_64) and win_amd64; 3.0.6.1 notes say "Python 3.14 (with-GIL)" but the PyPI classifiers stop at 3.13.                                                                                                                          | S9, S16  |
| Fact  | The docs' install page says Linux x86_64 and Windows support Python 3.8–3.13, while Linux aarch64 and macOS support "Python 3.8-3.13 in conda environment".                                                                                                                                                                                          | S16      |
| Fact  | `Session.connect` accepts `highAvailability`, `highAvailabilitySites`, `reconnect`, `tryReconnectNums`, `netTimeout`, `timeout`, `readTimeout`, `writeTimeout`, `usePublicName`; `compress` and `protocol` belong to the constructor.                                                                                                                | S16, S22 |
| Fact  | `enableASYNC` is the current name; `enableASYN` is the deprecated alias and warns when used.                                                                                                                                                                                                                                                         | S16, S22 |
| Fact  | Upload paths: `upload`, `table`, `TableAppender`, `TableUpserter`, `PartitionedTableAppender`, `MultithreadedTableWriter` (stream); `enableASYNC` upload is "not usually recommended". Arrow upload arrived in 3.0.6.0.                                                                                                                              | S16      |
| Fact  | In trial E2, over loopback, uploading a DataFrame of 200,000 rows and inserting it with `tableInsert` took a fraction of a second, while each small `run` call costs a round trip of its own.                                                                                                                                                        | S22      |
| Fact  | In trials E2 (client 3.0.6.2) and E3 (3.0.6.0), Arrow upload against server 3.00.6 closed the socket; the server logged `APISocketConsole::readReady Invalid data form 38`. A session with the default protocol refuses a `pyarrow.Table` upload and asks for `protocol='arrow'`; with that protocol, connect and a `run` that returns a table work. | S22      |
| Fact  | Official clients documented: C++, C#, Java, JDBC, JavaScript, Python, R, REST and Web (JSON) APIs, ODBC, Grafana datasource, AI DataLoader. No Go or Rust client is listed.                                                                                                                                                                          | S20      |

### Integrations and operations

| Label     | Finding                                                                                                                                                                                                                                                                                       | Notes         |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------- |
| Fact      | 46 plugins (Kafka, MySQL, ODBC, Parquet, Arrow, HDF5, HDFS, AWS, MongoDB, MQTT, Redis, MQ queues, ZMQ, XGBoost, and more); install with `listRemotePlugins()` then `installPlugin("name")`.                                                                                                   | S18           |
| Fact      | Plugin and server versions must match in the first three digits; a mismatch throws at load.                                                                                                                                                                                                   | S18           |
| Fact      | Server metrics are served at `http://ip:port/metrics` on each node's own port; `getPerf`, `getClusterPerf`, `getJobStat` need `perfMonitoring=true`.                                                                                                                                          | S19           |
| Fact      | A vendor-written Airflow provider exists (`dolphindb/airflow-provider-dolphindb`, last push 2023-11-24) and vendor DataX reader/writer repositories (2024-08-16, 2025-04-15).                                                                                                                 | S21           |
| Fact      | I found no vendor or community connector for Dagster, Prefect, dbt, DolphinScheduler, Flink, Kafka Connect, Debezium, OpenTelemetry, OpenLineage, OpenMetadata or DataHub.                                                                                                                    | S21           |
| Fact      | The Compose healthcheck posts the Web API login JSON to `/` and greps `"resultCode":"0"`; this matches the documented Web API (`resultCode`, "0-Normal 1-Exception"). The newer REST API (`/api/login`, `code`) exists from 2.00.14/3.00.2.                                                   | S17, S23, S22 |
| Fact      | In trial E1 the server answered `HTTP 200` on `/` within seconds of `docker run`; data lives under `/data/ddb/server/data` with storage at `data/local8848/storage`; `curl` 7.76.1 is in the image, `wget` is not.                                                                            | S22           |
| Inference | The healthcheck works but logs in with a fixed admin password on every probe, uses the legacy Web API rather than the REST API (available from 2.00.14/3.00.2), and passes only because the server is ready within seconds of `docker run`, well inside the healthcheck's 120 s start period. | S17, S22      |

### Finance use

| Label     | Finding                                                                                                                                                                                                                                | Notes    |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| Fact      | The vendor's factor guide recommends wide TSDB tables for factor storage (38 s write vs 150 s OLAP-narrow vs 226 s TSDB-narrow in its own benchmark), monthly partitions by factor, and UDF-per-factor with function views or modules. | S20      |
| Fact      | The same guide says `@state` UDFs computed in batch run unchanged in streaming engines, and history can be replayed through the same engine.                                                                                           | S20      |
| Fact      | `aj` (as-of join) and `context by` work on in-memory tables in 3.00.6 as documented.                                                                                                                                                   | S22      |
| Fact      | The Backtest plugin (backtesting engine) and the FICC pricing library are documented products; the kit's quant example uses neither.                                                                                                   | S1, S20  |
| Inference | The example exercises the right primitives (validity-window filter, `context by` statistics, `tableInsert`) but on an inline HASH database, not the wide-TSDB layout the guide prefers; that gap is a production design question.      | S20, S23 |

## Options and Recommendation

### R1. Client version and pin policy

| Option                                  | Cost       | Note                                                                                         |
| --------------------------------------- | ---------- | -------------------------------------------------------------------------------------------- |
| Pin `dolphindb==3.0.6.2` (current lock) | none       | Matches the newest PyPI release; cp312/313/314 wheels for macOS arm64 and Linux arm64 exist. |
| Pin `dolphindb==3.0.6.0`                | regression | The version that introduced Arrow upload still fails that upload against 3.00.6.             |
| Range `>=3.0.4.2,<3.1`                  | lock churn | The lockfile already pins exactly; a range invites untested minors into CI.                  |

**Recommendation**: keep the exact pin `3.0.6.2` and treat the PyPI project page
(`https://pypi.org/project/dolphindb/`, or its JSON API) as the source of truth for the weekly
refresh; keep the extra's floor (`>=3.0.4.2`) only as a lower bound for library users. Boundary:
re-check when the client's major or the server's 3.01 line appears.

### R2. Image tag policy

| Option                        | Cost             | Note                                                                           |
| ----------------------------- | ---------------- | ------------------------------------------------------------------------------ |
| `dolphindb/dolphindb:v3.00.6` | none             | Newest dual-architecture tag; the release the client 3.0.6.x documents target. |
| `v3.00.6.4`                   | arm64 hosts fail | Newest server, amd64-only.                                                     |
| `v3.00.5`                     | one minor behind | The proof target until 2026-11-16; has arm64.                                  |

**Recommendation**: move the integration profile to `v3.00.6`, keep `v3.00.5` documented as the
predecessor version that was proved, and never use a floating `latest` (the repository publishes
none). Boundary: a host that needs the newest patch must run amd64.

Taken up on 2026-11-16: the integration stack names `dolphindb/dolphindb:v3.00.6` by tag and digest,
and the heavy service tests passed on it that day.

### R3. Adapter API paths to use or drop

- Use `session.run(script)` for inline scripts and pass parameter values by rendering them into the
  script or by function-call form (`run("f", *args)`), never as a dict argument (`script.py` lines
  47–57, `call_with_params`, is the defect: against the real client a dict reaches `run`/`runFile`
  as a positional argument, and the session dies with "Failed to read response header").
- Drop the `runScript`/`runStream` fallbacks (they do not exist in the vendor client); keep `run`
  and `runFile` only.
- Drop the rule that a script must return a value, or scope it to callers that need one: a `None`
  return is a successful void script. If a caller needs a non-null marker, execute the script inside
  a wrapper (`def __r2(){ <script> }\n__r2()`) — the call is then the last statement — and still
  accept `None`, rather than raising.
- Drop the alias `{"enableASYNC": ("enableASYN",)}` in `sessions/factory.py` line 31; the direction
  is reversed and the current name should never be rewritten to the deprecated one.
- Keep `connect` keyword projection (high availability, reconnect, timeouts) — it matches the
  documented `connect` signature; drop `compress`/`protocol` validation against string tokens
  (`config/connection/session.py` lines 199–218 compare names, while the real constants are integers
  0–3), and pass the vendor constants through untouched.

### R4. Examples worth having

Keep the daily factor example; add nothing that needs an enterprise licence, a plugin or a cluster.
The one cheap addition with real value is a smoke script that writes to a TSDB `VALUE`+`HASH`
database the way the factor guide recommends, so the example's partitioning choice is exercised and
can be compared with the current HASH-only database.

### R5. Out of scope for the kit

Catalog, compute groups, HA clusters, multi-cluster, Orca, plugins, the Python Parser (alpha;
returned `False` on connect in trial E1), DolphinX/FeatureDB/pricing/Backtest, Grafana, Prometheus
scraping, OpenLineage-style lineage. Each needs a cluster, a licence, or a product decision the kit
does not own; the kit should name them as production concerns in the adapter README instead.

## Risks

| Risk                                                                                                         | Impact | Required closure                                                                                                           |
| ------------------------------------------------------------------------------------------------------------ | ------ | -------------------------------------------------------------------------------------------------------------------------- |
| The adapter treats void scripts as failures where the vendor reports success.                                | medium | Owner decision on the runner rule; a service test running a `dropTable`/`undef` script without an artificial return value. |
| `call_with_params` kills the session when params are non-empty.                                              | high   | One service test with a parameterised script against a real server; no use of `params` until fixed.                        |
| Licence terms for the image are not published on any page read.                                              | medium | Owner asks the vendor or reads the licence shipped in the image; until then pull only and publish nothing.                 |
| The newest patch (3.00.6.4) has no arm64 image and no dated release note.                                    | low    | Keep arm64 tests on `v3.00.6`; revisit when a dual-arch patch or dated note appears.                                       |
| Arrow upload fails in the clients that claim it, against server 3.00.6.                                      | low    | Do not adopt `PROTOCOL_ARROW`; retest on the next client and server patch.                                                 |
| Version facts move every few weeks.                                                                          | medium | Review triggers below; the Evidence Inventory keeps the dated baselines.                                                   |
| Community node/memory numbers rest on two tutorial sentences plus the shipped licence, not an edition table. | low    | Treat the `license()` output of the pinned image as the authority; re-read it on any new image.                            |

## Promotion Map

| Finding to promote                                | Target surface                                                  | Required proof                                                                              |
| ------------------------------------------------- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Client pin and image tag policy                   | dependency lock and integration README                          | a passing `heavy` profile run on `v3.00.6` with client `3.0.6.2`, recorded by the owner     |
| The void-script runner rule and the params defect | OpenSpec change on the adapter requirement, then code           | a service test running a void DDL script and a parameterised script through the real client |
| The alias and protocol-token defects              | adapter unit tests and the configuration-projection requirement | failing test first, then projection through vendor constants                                |
| Community edition is enough for tests             | adapter README or guide note                                    | the `license()` output captured from the pinned image (trial E1)                            |
| Ecosystem parts out of scope                      | the same README note                                            | owner acceptance that no test depends on them                                               |

## Open Questions

1. Should the runner accept `None` (void scripts), or keep the "must return a value" contract and
   document a sentinel wrapper for script authors? Answered on 2026-11-28: the Change
   `dolphindb-adapter-repairs` takes a script without a result as a successful run.
2. Is the `params` path dead code that can be removed, or a contract something depends on? It is not
   dead: the DolphinDB source and the client-backed sink of `di-effect-data` call the client's
   `run_script` with a mapping that always holds the target table, which the source spec requires,
   so through the adapter's client they always take the path that failed in run E4 (read from the
   code on 2026-11-15; the connectors themselves were not run against a server). The quant daily
   example calls the runner directly with an empty mapping, which is why it works. No consumer
   outside this repository was read. Answered on 2026-11-30: the Change `dolphindb-adapter-repairs`
   uploads the parameters as the session variable `params` and the sink's data as `data`; a mapping
   is never passed to the client as a positional argument.
3. May the integration image move from `v3.00.5` to `v3.00.6`, and is the amd64-only `v3.00.6.4`
   ever needed? The first half is answered: the owner allowed image upgrades on 2026-11-14, and the
   image moved on 2026-11-16. The second half stays open.
4. Does any consumer need the Python Parser (`parser="python"`)? It is alpha, and a connect with
   `parser="python"` returned `False` in trial E1.
5. Should the factor example adopt the guide's wide-TSDB layout, or stay on the current
   HASH-partitioned databases?

## Review Triggers

- A 3.01 server minor or a 3.00.7 release note appears.
- A client release changes `connect`, `upload`, the protocol constants or the async parameter.
- A dual-architecture `v3.00.6.x` tag appears, or a dated note for 3.00.6.3 or 3.00.6.4.
- The vendor publishes licence or edition terms for the image.
- The owner opens a change touching the adapter's runner rule or configuration projection.
- Six months pass without any of the above (2027-05-15).

## Runs

The trials used loopback ports and one container at a time, and removed the container afterwards.
The condensed commands and output that this page held are in its edition at the local, unpublished
lane commit `64e6dffcb`; the raw probe output was not kept.

- **E1**, 2026-11-15, no repository code: server behaviour, the shipped licence and the parsers,
  with client 3.0.6.2 on CPython 3.12.16 against the image `dolphindb/dolphindb:v3.00.6` for
  linux/arm64 (index digest `sha256:ab62f061be5b…a95b`), which reports `version()` as
  `3.00.6 2026.07.07 LINUX_ABI ARM64`.
- **E2**, 2026-11-15, no repository code: writes, round trips and Arrow upload, with client 3.0.6.2
  and pyarrow 26.0.1 against the same image.
- **E3**, 2026-11-15, no repository code: Arrow upload again, with client 3.0.6.0, the version that
  introduced it, and pyarrow 26.0.1 against the same image.
- **E4**, 2026-11-15, commit not recorded, run by the maintainer: the product's own runner,
  `run_dolphindb_script`, with client 3.0.6.2 against the image `v3.00.5`, repeating two findings of
  E1.

## Appendix: In-repository inventory

Paths are relative to the repository root. Line numbers are those of the code read on 2026-11-15
(S23).

| Path                                                                                                                                                                                               | What it holds                                                                                                                                                        | What this study says about it                                                                                                                                                              |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `packages/di-effect-adapters/src/di_effect_adapters/database/dolphindb/script.py`                                                                                                                  | `run_dolphindb_script`, `call_with_params`, `resolve_run_inline`, `resolve_run_file`                                                                                 | Defects: dict passed straight into `run`/`runFile` (lines 47–57) kills the session; `runScript`/`runStream` names do not exist (lines 60–66); `None` result raised as error (lines 38–44). |
| `…/sessions/factory.py`                                                                                                                                                                            | session creation, connect keyword projection                                                                                                                         | `_SESSION_KEYWORD_ALIASES = {"enableASYNC": ("enableASYN",)}` (line 31) reverses the vendor's migration; connect arguments otherwise match the documented signature.                       |
| `…/config/connection/session.py`                                                                                                                                                                   | `Session(...)` option projection and validators                                                                                                                      | Compress/protocol validation compares string tokens (lines 199–218) while the client exposes integer constants `PROTOCOL_DEFAULT=0 … PROTOCOL_ARROW=3`.                                    |
| `…/config/connection/connect.py`                                                                                                                                                                   | `Session.connect(...)` options                                                                                                                                       | Matches the documented keyword set (startup, high availability, reconnect, timeouts).                                                                                                      |
| `…/sessions/wrapper.py`, `…/sessions/reuse/{pool,client}.py`, `…/providers.py`                                                                                                                     | wrapper, self-managed pool (max 5), DI providers                                                                                                                     | No vendor-API conflict found; the pool creates one `Session` per slot, which is the documented way to get concurrency (the session is not documented as thread-safe).                      |
| `packages/di-effect-data/src/di_effect_data/io/connectors/database/dolphindb/{source,params}.py`, `io/spec/database/dolphindb/{source,sink}.py`, `io/connectors/registration/database/dolphindb/*` | source/sink DSL and registration                                                                                                                                     | Requires `res://` URIs of type `ddb`; sink needs a client or a JSON fallback path. Consistent with the adapter surfaces above.                                                             |
| `examples/data_platform/quant/_daily_factor_pipeline/dolphindb.py`                                                                                                                                 | env wiring, `upload`, `tableInsert(loadTable(...))`, `run` of factor code                                                                                            | Uses `session.run(script)` for scripts and `upload` for DataFrames, which is the documented path; default URL host:8848.                                                                   |
| `resources/packs/examples/ddb/examples/quant-scenarios/*.dos`                                                                                                                                      | `ensure-table`, `reset-table`, `quant-factor-daily`                                                                                                                  | `ensure_table` creates a HASH database; the factor script ends with `defined([...], DEF)` so the runner sees a value — the artificial-return pattern the vendor does not need.             |
| `tools/integration/docker-compose.integration.yml` (profile `heavy`), `integration.env`                                                                                                            | image `dolphindb/dolphindb:v3.00.6` by tag and digest since 2026-11-16 (`v3.00.5` when the study was made), loopback port 8848, JSON-login healthcheck, named volume | Healthcheck matches the documented Web API and worked in my trial of the same shape; the tag lagged the newest dual-arch release until 2026-11-16.                                         |
| `uv.lock`, `packages/di-effect-adapters/pyproject.toml`                                                                                                                                            | `dolphindb==3.0.6.2`, extra floor `>=3.0.4.2`                                                                                                                        | Matches the newest PyPI release of 2026-11-09.                                                                                                                                             |

## Supersession note on `docs/research/dolphindb-evaluation.md`

The older dossier (2026-10-09, Candidate) cites no version, port or release fact, so nothing in it
contradicts 3.00; its judgments still hold as study framing:

- Strength list (time-series orientation, SQL, streaming, Python integration) — holds on 3.00; the
  Factor Guide and streaming engines pages support it.
- "Specialized analytical path, not general persistence" — holds; catalog and compute groups are
  production features the kit does not test.
- Lower-confidence areas (CDC merge, HA/DR, audit) — partly superseded: 3.00 documents PKEY for CDC,
  Raft controllers with 3+ nodes, and `getAuditLog`/ACL audit. What remains unproved is the
  evidence, not the feature.
- POC evidence pack and anti-promotions — unchanged; this study verifies vendor facts, not the POC.
  Superseded: the implication that evaluation can proceed without pinning a version — client
  3.0.6.x, server 3.00.5/3.00.6 and image tags now move monthly.
