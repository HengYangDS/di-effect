# Design: DolphinDB Gates Measured on Loopback

## Context

DR-0060 accepted DolphinDB as the primary warehouse and compute hub and left its gates
unmeasured; the revision Change `dolphindb-lake-fusion-revision` puts the DolphinDB-side gate
Change third in its Change sequence. `proposal.md` states
why the record changes; DR-0065 records the results. This design carries what the runs tested,
the figures, the conditions they hold under and the gates that remain open. The affected
capability is `data-platform`; `archive-lake`, `research-lake`, `research-factors`,
`catalog-lineage` and `telemetry` are unaffected.

The runs used DolphinDB server 3.00.6 (ARM64 build) in a local container over loopback, with
the official Python client 3.0.6.3 and Python 3.14. Orca and streaming HA need configuration
added to the server's file; the container used the trial licence shipped with the image. Scripts
and raw results live in the ignored local evidence directory
`build/evidence/dolphindb-gate-measurement/`.

## Goals / Non-Goals

**Goals.** Measure the gates that fit one loopback host and the trial licence: Orca throughput,
checkpoint recovery time, the conditions of exactly-once, the licence fields and node cap, and
whether the server carries OIDC; attempt the HA stream table for its write rate.

**Non-Goals.** Cross-host object-storage latency, Arrow pull speed and type fidelity beyond
DR-0060's loopback figure, the catalog authorization boundary, paid-edition licence billing,
choosing an identity route, and changing any requirement or package.

## Measured gates

| Gate                                                                                                  | Result on loopback                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Evidence                                                                                                          |
| ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Orca throughput (5M ticks, 100 symbols)                                                               | 5,000,000 ticks written in 50 batches of 100,000 rows (one 1-second tick per symbol, 50,000 seconds per symbol) through a 60-second tumbling `timeSeriesEngine` keyed by symbol into a `keyedBuffer`: 83,400 bars, 834 per symbol. End-to-end from the first append call until the output reached 83,300 rows: 0.330 to 0.343 s over three repeats; the append calls alone took 0.320 to 0.333 s. That is 1.46 to 1.52 × 10⁷ ticks/s and 2.4 to 2.5 × 10⁵ bars/s. Four workers, checkpoints disabled during this run.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | `bench.py`, `bench_results3.json`                                                                                 |
| Checkpoint configuration, recovery time and exactly-once                                              | Checkpoint configuration keys: `enable`, `interval` in milliseconds (minimum 10,000), `timeout`, `alignedTimeout`, `minIntervalBetweenCkpt`, `consecutiveFailures`, `maxConcurrentCheckpoints`, `maxRetainedCheckpointsCfg`; `checkpointMod` is derived from the output tables and cannot be set on a graph whose output is not keyed: a non-keyed `buffer` gives `at_least_once`, a `keyedBuffer` on `symbol`ts gives `exactly_once`, and setting `exactly_once` on the non-keyed graph is refused ("invalid config value of checkpointMod"). Successful checkpoint jobs took 52 and 72 ms. Crash drill by a Docker container restart: the container was healthy 2.22 to 2.25 s after the restart command returned and the graph reported running 7 ms after that in both drills. The at-least-once graph replayed the 10 bars written after its last checkpoint as duplicate rows (18 distinct keys, 18 rows before restart, 28 rows after); the exactly-once graph stayed at 18 rows and 18 keys, with no duplicate and no loss. A later batch was processed in both after recovery. | `recovery.py`, `recovery_results_clean.json`                                                                      |
| OIDC                                                                                                  | DolphinDB 3.00.6 documents OAuth 2.0 single sign-on (`oauthLogin`, added in 3.00.2), not OpenID Connect. The server binary carries 65 `oauth` strings (for example `OAuthLogin`, `oauthLoginAuthenticate`) and no `openid` or `jwks` string; 8 binary lines match `oidc`, and those sampled are C++ mangled names containing `VoidC`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | `probe_licence_oidc.py`, `licence_oidc_probe.json`; DolphinDB documentation, Single Sign-On                       |
| Licence fields and node cap                                                                           | The trial licence reports `licenseType` 0, clientName "Trial Users", expiration 2042-01-01, `maxNodes` 3, `maxCoresPerNode` 2, `maxMemoryPerNode` 8, `bindCPU` true, `modules` 0. The cap is enforced: a cluster of one agent and three data nodes is refused at node start with "The number of nodes [4] exceeds the max number of nodes specified in the license file [3]"; with no agent entry in the node list the controller answers `startDataNode` with "There is no agent in this cluster localhost".                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | `probe_licence_oidc.py`, `licence_oidc_probe.json`; `cluster_attempt.json`                                        |
| HA stream write rate                                                                                  | not measured: a Raft group needs at least 3 data nodes, and those with the agent the controller requires make 4 nodes, over the trial licence's 3.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | `cluster_attempt.json`; DolphinDB documentation, Stream High Availability                                         |
| Licence billing for a paid edition                                                                    | not measured                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | needs the vendor's quote                                                                                          |
| Cross-host object-storage latency, Arrow pull speed and type fidelity, catalog authorization boundary | not measured by this Change                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | belong to DR-0060's measuring list; DR-0060 already holds a loopback Arrow pull figure of 0.11 s per million rows |

## Decisions

- **Record the measured gates in DR-0065.** DR-0060 stays accepted and gains DR-0065 under
  `updated_by` with marks after the gate sentence and the not-yet-measured sentence that
  DR-0065 adds to.
- **Orca exactly-once is a property of keyed outputs.** The measured difference is the sink:
  a `keyedBuffer` keyed on (`symbol`, `ts`) gives `exactly_once` and replayed nothing after
  restart, while a plain `buffer` is `at_least_once` and replayed the 10 uncheckpointed bars as
  duplicates. DolphinDB documents exactly-once as available only when every public stream table
  other than sources is a `keyedStreamTable` or `latestKeyedStreamTable`, with key-level
  deduplication held in memory and not globally. A graph that feeds the warehouse therefore
  needs keyed outputs whose keys match the warehouse's dedup key; no requirement is changed here.
- **The OIDC gate does not pass on the server alone.** DolphinDB offers OAuth 2.0 single
  sign-on, not OpenID Connect; a route that keeps the repository's one OIDC identity needs an
  identity bridge outside the server or vendor support, and no route is chosen here.
- **HA stream write rate and paid licence billing stay open.** The trial licence's 3-node cap
  blocks the smallest HA streaming cluster (agent plus 3 data nodes); the gate needs a licence
  with `maxNodes` of at least 4, and billing needs the vendor's quote.

## Risks / Trade-offs

- **Loopback figures are mechanism and order of magnitude.** One container on one host, four
  workers, in-memory tables, loopback client, checkpoints disabled in the throughput run; these
  are not multi-node figures and not throughput with checkpointing enabled.
- **Exactly-once is bounded by the key and in memory.** Per-row hashes are not the unit of
  deduplication here: two observations with different key values are different rows, and the
  documentation places deduplication state in memory per key, so it does not survive a lost
  coordinator by itself.
- **The crash drill restarts the container, not a process under load.** `docker restart` stops
  the single node and starts it again, taking 7.5 to 8.1 s as a command and 2.2 s more to become
  healthy; no failure was injected during a checkpoint.
- **The OIDC finding is bounded to one build.** Other DolphinDB versions, editions and
  deployments were not tested, and an external OIDC-to-OAuth bridge was not tested.
- **HA stream write rate was not exercised.** No figure exists for the HA stream table; it
  is not estimated from the single-node measurements.

## Change sequence

| Step | Change                                                                   | Lands                                                                                                                                      |
| ---- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| 1    | `dolphindb-lake-fusion-revision`                                         | DR-0060 and the marks on DR-0059                                                                                                           |
| 2    | The exporter Change                                                      | Lake-side Arrow pull, closed-partition export, manifest transaction, high-water mark and fingerprint; its tests cover the write discipline |
| 3    | `dolphindb-gate-measurement` (this Change)                               | DR-0065, the marks on DR-0060 and the index rows                                                                                           |
| 4    | The `data-platform` delta Change                                         | DolphinDB primary with CDC and stream tables, Orca, tiered storage and the lakehouse export as declared requirements and tests             |
| 5    | The `research-lake`, `research-factors` and `archive-lake` delta Changes | Lake tables for exported history, raw ODS and research-derived data; the frozen archive policy unchanged                                   |

A later gate Change or vendor engagement covers HA stream write rate, paid licence billing,
cross-host latency, Arrow fidelity and the catalog authorization boundary.

## Verification

- This Change sets `skip_specs: true` in `.openspec.yaml`; OpenSpec validation must accept the
  Change with no delta spec.
- The record form must show five sections in order, the front matter keys in order, `updates` on
  DR-0065 and `updated_by` on DR-0060, one mark on each amended sentence with its link, and the
  index rows in `docs/decisions/README.md`.
- `ethos lane format --check` must report no drift on the changed Markdown files.
