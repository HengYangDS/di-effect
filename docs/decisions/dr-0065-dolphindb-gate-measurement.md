---
subject: di-effect:decision:dolphindb-gate-measurement
role: decision
state: canonical
decision_id: DR-0065
decision_status: accepted
date: 2026-12-21
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0065: DolphinDB Gates Measured on Loopback

## Context

DR-0060 accepted DolphinDB as the primary warehouse and compute hub with its gates unmeasured,
and the revision Change `dolphindb-lake-fusion-revision` puts the DolphinDB-side gate Change
third in its Change sequence. On 2026-12-21 the owner asked
to continue with the next implementation Change. The gates that fit one loopback host and the
trial licence were run against DolphinDB server 3.00.6 (ARM64 build) in a local container; the
HA stream write rate was attempted and blocked by the licence's node cap. This record states
what those runs show, what they leave open and what the identity and licence results mean for
the accepted direction.

## Decision

**On loopback, Orca passes the throughput gate and the exactly-once gate with keyed outputs, a
checkpoint recovers on restart, and the server offers OAuth 2.0 single sign-on but not OIDC;
the trial licence caps the cluster at three nodes, which blocks an HA streaming cluster.**

- **Orca throughput.** Five million ticks for 100 symbols (one 1-second tick per symbol, 50,000
  seconds per symbol), written in 50 batches of 100,000 rows through a 60-second tumbling
  `timeSeriesEngine` keyed by symbol into a `keyedBuffer`, produced 83,400 bars, 834 per symbol.
  From the first append call until the output reached 83,300 rows took 0.330 to 0.343 seconds
  over three repeats; the append calls alone took 0.320 to 0.333 seconds. That is 1.46 to 1.52 ×
  10⁷ ticks per second and 2.4 to 2.5 × 10⁵ bars per second. The run used a single node with
  four workers over loopback, in-memory tables and checkpoints disabled.
- **Checkpoint recovery and exactly-once.** The checkpoint configuration takes `enable`,
  `interval` in milliseconds with a minimum of 10,000, `timeout`, `alignedTimeout`,
  `minIntervalBetweenCkpt`, `consecutiveFailures`, `maxConcurrentCheckpoints` and
  `maxRetainedCheckpointsCfg`; `checkpointMod` is derived from the output tables: a non-keyed
  `buffer` gives `at_least_once`, a `keyedBuffer` keyed on `symbol`ts gives `exactly_once`, and
  setting `exactly_once` on the non-keyed graph was refused with "invalid config value of
  checkpointMod". Successful checkpoint jobs took 52 and 72 milliseconds. In a crash drill by a Docker
  container restart, the container was healthy 2.22 to 2.25 seconds after the restart command
  returned and the graph reported running 7 milliseconds after that in both drills. The at-least-once
  graph replayed the 10 bars written after its last checkpoint as duplicate rows (18 distinct
  keys: 18 rows before the restart, 28 after it); the exactly-once graph stayed at 18 rows and
  18 keys, with no duplicate and no loss. A batch written after recovery was processed by both.
  DolphinDB documents exactly-once as available only when every public stream table other than
  the sources is a `keyedStreamTable` or `latestKeyedStreamTable`, with deduplication per key
  held in memory and not globally.
- **OIDC.** DolphinDB 3.00.6 documents OAuth 2.0 single sign-on (`oauthLogin`, added in 3.00.2)
  and not OpenID Connect. The server binary carries 65 `oauth` strings (for example
  `OAuthLogin`, `oauthLoginAuthenticate`) and no `openid` or `jwks` string; 8 binary lines match `oidc`,
  and those sampled are C++ mangled names containing `VoidC`. The server's own sign-in is
  therefore OAuth 2.0 and
  no OIDC discovery or key surface was found in this build.
- **Licence fields and node cap.** The trial licence reports `licenseType` 0, clientName "Trial
  Users", expiration 2042-01-01, `maxNodes` 3, `maxCoresPerNode` 2, `maxMemoryPerNode` 8,
  `bindCPU` true and `modules` 0. The node cap is enforced: a cluster of one agent and three
  data nodes was refused at node start with "The number of nodes [4] exceeds the max number of
  nodes specified in the license file [3]", and with no agent entry in the node list the
  controller answered `startDataNode` with "There is no agent in this cluster localhost". The
  paid edition's caps and billing are quote-only and were not measured.
- **HA stream write rate.** Not measured. A streaming Raft group needs at least three data
  nodes, and those with the agent the controller requires make four nodes, one over the trial
  licence's three.

**What follows for the accepted direction.** Four of the six gates in DR-0060's third step are
measured on loopback. An Orca graph that feeds the warehouse promises exactly-once only through
keyed outputs whose key matches the warehouse's dedup key; a graph ending in a plain buffer is
at-least-once and replays duplicates after a restart. The server's own sign-in is OAuth 2.0, so
keeping the repository's one OIDC identity needs a bridge outside the server or vendor support.
An HA streaming deployment waits for a licence with at least four nodes, and the paid edition's
billing waits for the vendor's quote. DR-0060's ruling stays in force.

## Alternatives Rejected

- **Treating the loopback runs as closure for the Orca and HA gates.** The throughput run is
  one node with checkpoints disabled, and no HA cluster ran; HA stream write rate, paid licence
  billing, cross-host latency, Arrow fidelity and the catalog authorization boundary remain
  unmeasured.
- **Treating the OAuth strings or the `oidc` matches as OIDC support.** The `oidc` matches
  sampled are C++ mangled names containing `VoidC` (as in `VoidC1Ebb`), the binary has no
  `openid` or `jwks` string, and the documentation describes OAuth 2.0 single sign-on.
- **Treating exactly-once as a graph-wide or durable guarantee.** The measured result is for a
  `keyedBuffer` on (`symbol`, `ts`); the non-keyed graph replayed duplicates after restart, and
  the documentation places deduplication per key in memory, not globally.
- **Estimating HA stream write rate from the single-node runs or from the refused cluster.** No
  HA cluster started; the trial licence's three-node cap refused the four-node minimum, so
  there is no figure to record.
- **Reading the trial licence's terms as the commercial terms.** The paid edition's caps and
  billing were not quoted and are not inferred from the trial licence.

## Consequences and Boundary

DR-0060 is updated in part: the gate sentence and the not-yet-measured sentence under Evidence
and Revisit carry "(Added to by DR-0065.)" with its link, `relations.updated_by` lists DR-0061
and DR-0065, and the rest of DR-0060 stays in force. No requirement, package or behaviour
changes; the specifications keep DR-0060's direction.

Still unmeasured: HA stream write rate; licence billing for a paid edition; cross-host
object-storage latency; Arrow pull speed and type fidelity beyond DR-0060's loopback figure;
and the catalog authorization boundary.

## Evidence and Revisit

The repository owner asked on 2026-12-21 to continue with the next implementation Change, and
the Change `dolphindb-gate-measurement` ran and records the gates. Measured on one host on
2026-12-21 against DolphinDB server 3.00.6 (ARM64 container build; Python client 3.0.6.3;
Python 3.14) over loopback, with Orca enabled by `enableORCA=true` and a persistence directory
on the single node. The scripts and raw result files are in the ignored local evidence directory
`build/evidence/dolphindb-gate-measurement/`: `bench.py` and `bench_results3.json` for
throughput; `recovery.py` and `recovery_results_clean.json` for checkpoint recovery and the two
consistency modes; `probe_licence_oidc.py` and `licence_oidc_probe.json` for the licence fields
and the binary strings; and `cluster_attempt.json`, the notes recorded from the cluster attempt
after its containers were removed. Documentation read: the DolphinDB Stream
High Availability, `haStreamTable`, `setOrcaCheckpointConfig`, `getOrcaCheckpointJobInfo` and
Single Sign-On pages at 3.00.

Revisit when a gate reports (HA stream write rate, paid licence billing, cross-host latency,
Arrow fidelity, catalog authorization boundary); when a DolphinDB licence with at least four
nodes is quoted; when a DolphinDB 3.x release adds OpenID Connect or changes stream-table
consistency; or when the owner chooses an identity route.
