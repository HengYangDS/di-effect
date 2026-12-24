---
subject: di-effect:research:ruling-and-code-differences
role: research
state: canonical
relations:
  part_of: README.md
---

# Differences Between Rulings in Force and the Code

- **Last Updated**: 2026-12-24; the inventory and the lane head it rests on are of 2026-11-15
- **Status**: Promoted; the carrier Changes named in the Promotion Map landed between 2026-11-28
  and 2026-12-03: `governance-access-model-removal`, `data-platform-companion-services`,
  `dolphindb-adapter-repairs`, `decision-record-amendments`, `ruling-and-code-repairs` with its
  group Changes, `connector-client-placement` and `tooling-core-runtime-convergence`. U56 and O8
  need no work. Two carriers do not cite this study in their own proposals:
  `connector-client-placement` cites the Change `ruling-and-code-repairs`, and
  `tooling-core-runtime-convergence` cites the decisions page in its design. Check 1 of this
  study has not been repeated since `tooling-core-runtime-convergence` landed. The questions that
  the study left open were decided on 2026-11-17, three excepted; the parts [Decisions][decisions]
  and [Decisions 14 To 22][decisions-14-to-22] hold each decision and its check, and the first
  also the judgment of 2026-11-28
- **Research class**: other: an audit of the decision records against the code
- **Source corpus**: an inventory of 159 rows made on 2026-11-15 from the 42 decision records and
  the code of the lane, between heads `228d9c787` and `3cd28ee8e`; the delta specifications of the
  Change `tooling-core-runtime-convergence`, three draft proposals and the notes of two guide
  rewrites, read at head `2faf29360`; twenty experiments at that head, made on 2026-11-15 and
  2026-11-16 (part [Experiments][experiments])
- **Normative status**: none. The records under [`docs/decisions/`](../decisions/README.md) hold the
  rulings and `openspec/specs/` the accepted requirements; this study changes neither
- **Confidence**: high on the record line of every row and on the 30 rows whose facts this study
  read or ran again; medium on the other 129 rows, which rest on the inventory's checks; high on the
  twelve findings outside the records, each reproduced. A class is a proposal, not a measurement

## Question

Where do the rulings in force and the code disagree, and for each difference: is the ruling stale,
is the code defective, has the object left, or can the evidence not say?

A ruling in force is a statement of a decision record under `docs/decisions/`. A difference is a
place where a record itself states that the code does not do what the record rules; 136 of the 159
rows sit in a record's section "Evidence and Revisit".

## Non-Goals

- Deciding. A class is a proposal: the owner decides, in a record or in an OpenSpec Change.
- Repairing. This study changes no code, no record, no specification and no draft Change.
- Judging whether a ruling is right. A stale ruling is one whose words no longer fit the code.
- Finding differences that no record states. The one exception is the twelve product findings that
  two guide rewrites met, in the part [outside the records][outside].
- The 22 paragraphs of the records that describe a dropped prototype. The inventory gave them no
  row. Four records state no difference: DR-0012, DR-0013, DR-0024 and DR-0049.

## Evidence

### Sources

| #   | Publisher   | URL                                                                                             | Stated version/date | Read                     | Class |
| --- | ----------- | ----------------------------------------------------------------------------------------------- | ------------------- | ------------------------ | ----- |
| S1  | Repository  | not a web source: the 42 records under `docs/decisions/`, read whole by the inventory           | `3cd28ee8e`         | 2026-11-15               | Fact  |
| S2  | Repository  | not a web source: the code under `packages/`, `tests/`, `examples/` and `.config/`              | `228d9c787`         | 2026-11-15               | Fact  |
| S3  | Repository  | not a web source: the five accepted capabilities under `openspec/specs/`, 59 requirements       | `2faf29360`         | 2026-11-15               | Fact  |
| S4  | Repository  | not a web source: the delta specifications of the Change `tooling-core-runtime-convergence`     | `2faf29360`         | 2026-11-15               | Fact  |
| S5  | Repository  | not a web source: the proposals of the three draft Changes under `openspec/changes/`            | `2faf29360`         | 2026-11-15               | Fact  |
| S6  | Run         | not a web source: the probes of the inventory; 38 of them run again after the head moved        | 2026-11-15          | 2026-11-15               | Run   |
| S7  | Run         | not a web source: three rows repeated by the maintainer at `2faf29360`                          | 2026-11-15          | 2026-11-15               | Run   |
| S8  | Run         | not a web source: experiments E1 to E20 of this study at `2faf29360`                            | 2026-11-15          | 2026-11-15 to 2026-11-16 | Run   |
| S9  | Local notes | not a web source: the notes of two guide rewrites of 2026-11-15, in an ignored work folder      | 2026-11-15          | 2026-11-15               | Fact  |
| S10 | Repository  | not a web source: the guides under `docs/guides/` and `docs/architecture/` that eight rows name | `2faf29360`         | 2026-11-16               | Fact  |

### Who read and ran what

- **The inventory** (S1, S2, S6), made by the maintainer under the owner's delegation, read the 42
  records whole on 2026-11-15, with the lane read only. The lane head was `228d9c787` at the start
  and moved by seven commits while it read; its line numbers are those of `3cd28ee8e`. A script
  checked every row: the record line exists, the 83 cited tests exist by name, the 38 cited
  requirements match a heading and the 178 cited `path:line` resolve. It did not read `docs/guides`
  or `docs/architecture`. The parts of this study hold every row of its table.
- **The maintainer** (S7), which led the inventory, repeated three rows at `2faf29360` on
  2026-11-15. A hand-built Computation whose effect returns 42 gives 42 from the synchronous `run`
  and `ContractError` from the asynchronous one (DR-0004:149). A registered `on_event` handler that
  raises `OSError` makes both `run` and `resolve` raise `OSError`, where one that raises
  `RuntimeError` is contained (DR-0027:210). Of the framework errors that can be built from a
  message alone, `with_context` and `with_code` work on six and raise `TypeError` on
  `ResolutionTimeoutError` (DR-0007:182); it did not judge the six further classes, which take other
  constructor arguments.
- **This study** (S3, S4, S5, S8, S9, S10), made at `2faf29360` by an agent working for the
  maintainer, made three checks on 2026-11-15 and 2026-11-16.

### Check 1: requirements on departed objects

The inventory read `openspec/specs/` as it stands. The lane's own Change already removes or restates
requirements. Its deltas for the five capabilities remove 38 of the 59 requirements, modify 2, add
12 and leave 19 ([E19][experiments]). For each of the 33 rows that name a requirement, and for one
more that names a scenario, the column "Requirement that states it" of the parts now says what the
delta does.

- Seven of the eight rows of the unit "accepted requirements on departed objects" are settled by the
  delta: it removes the two package-topology requirements, and it restates the two hashing
  requirements without Rust and the release requirement without the DocOS indexes. They are settled
  when the Change lands; until then the accepted text stands.
- One row stays open, DR-0035:322. The delta removes pipeline-ir "Execution IR Separates Worker
  Fabrics From External Orchestrator Exports" and leaves package-isolation "Worker-Fabric Concepts
  Live In Worker-Owned Namespaces", which asks for Temporal helpers under
  `di_effect_orchestration.workers`. That package has no `workers`.
- The delta leaves layer-direction "Governed Runtime Capabilities Use Canonical Owners Directly",
  which names `di_effect_core.concurrency.asyncio.to_thread` as an owner. No `to_thread` exists
  under `packages/`; the bridge is `run_sync_callable` (row DR-0010 appendix:39).
- One restated requirement makes three differences sharper. "Import Direction Follows Declared
  Contracts" asks for declared import contracts between the core layers and for a failing check on
  an import of a retired package; the kept import-linter file declares two contracts, neither for
  the core layers, and its forbidden list holds five names (rows DR-0002:202, DR-0032:123,
  DR-0040:193).
- Since 2026-11-17 the lane's Change takes the three points above: its deltas remove the first
  requirement and restate the second with `run_sync_callable`, and its import-linter file declares a
  contract for the core layers ([decisions][decisions], decisions 2 and 3).

### Check 2: rows that moved

All 159 record lines hold the same text at `2faf29360` as at `3cd28ee8e`, at the same number
([E18][experiments]). No row moved and none is gone. The seven commits that the inventory saw came
before its numbers were fixed. Three commits followed; they changed one line under
`docs/decisions/`, line 370 of DR-0036, the tail of the sentence behind row DR-0036:368. Between
`228d9c787` and `2faf29360` nothing under `packages/`, `tests/` or `examples/` changed but three
README files, and one data file left: the JSON copy of the metadata registry (row DR-0034:305).

The same check read the pages that the inventory could not read. One class changes: the
access-control sections of both governance guides are gone since commit `4da15dfa1`, so row
DR-0051:72 is closed. Seven other rows gained a fact read from a page and keep their class:
DR-0020:243, DR-0020:255, DR-0023:283, DR-0034:298, DR-0035:297, DR-0036:366 and DR-0036:368.

### Check 3: findings that no record states

This study took fifteen product findings from the notes of the two guide rewrites: the six that the
first lists, and nine of the second, on the hook manager, the fields of a computation, the timeout
limits, the limit variables, the benchmarks and the events of a missing key. Twelve are reproduced
and are rows O1 to O12 of the part [outside the records][outside]. Two are rows of the inventory
already and were reproduced again (DR-0034:281 with DR-0035:292, and DR-0036:332). One could not be
reproduced and is dropped: a broken link in `tests/benchmarks/README.md`, which left the file with
commit `c029e6dc5`.

The check also read the rows of the inventory's unit "hook emission never raises" against the code's
own words. The hook manager contains six exception types and lets every other pass
([E1][experiments]). The comment above the tuple says why: it is narrower than the default safe set
"because hook handlers must not swallow OSError/ArithmeticError from business logic". DR-0027 states
the invariant as "hook emission must not raise, and a plugin failure cannot affect core execution",
and its acceptance condition 2 already bounds the rule to the six types. Two stated intents
disagree, so rows DR-0027:210 and DR-0011:188 move from defect to "to judge".

## Findings

| Label     | Finding                                                                                                                                                                                                                                                                                                                                                                                                                                 | Notes                      |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| Fact      | 38 of the 42 records state 159 differences between their ruling and the code                                                                                                                                                                                                                                                                                                                                                            | S1, S2                     |
| Fact      | No record line moved or vanished between the inventory's commit and the head                                                                                                                                                                                                                                                                                                                                                            | E18                        |
| Fact      | The delta of the lane's Change removes or restates every requirement behind seven rows on departed objects, and leaves two requirements that still name one                                                                                                                                                                                                                                                                             | S3, S4, E19                |
| Fact      | The hook manager lets `OSError`, `ZeroDivisionError` and `AssertionError` of a handler reach the caller of `resolve` and `run`, by a choice that a comment states                                                                                                                                                                                                                                                                       | S2, S7, E1                 |
| Fact      | Twelve product findings that no record states reproduce at the head                                                                                                                                                                                                                                                                                                                                                                     | S9, E7 to E17              |
| Inference | After the checks 45 rows are defects, 66 are stale rulings, 32 speak of departed objects (7 of them settled) and 16 are to judge (1 of them closed)                                                                                                                                                                                                                                                                                     | the parts                  |
| Inference | 85 rows in 25 units change words in a record or a specification and no behaviour (the proposal of 2026-11-16; judged again on 2026-11-28, 30 of these rows, with the rows of U17 and U19, 32 in all, also change code); 41 rows in 15 units change code; 15 rows in 9 units waited for the owner or for a trial, and all were decided on 2026-11-17 ([decisions][decisions]); 13 rows in 6 units are held by two drafts; 5 need nothing | Options and Recommendation |
| Inference | 13 of the 45 defects had a carrier when the study was made: 12 in two draft Changes and one in task 5.5 of the lane's Change. Of the other 32, the draft `ruling-and-code-repairs` of 2026-11-16 names 29, and three waited with the hook decision (U16), decided on 2026-11-17: they enter that draft                                                                                                                                  | S5, [defects.md][defects]  |
| Inference | 136 rows sit in the section "Evidence and Revisit" of their record: the record states the difference already, and not which side gives way                                                                                                                                                                                                                                                                                              | S1                         |

### Counts by class

| Class               | Inventory | After the three checks          | Part                              |
| ------------------- | --------- | ------------------------------- | --------------------------------- |
| defect              | 47        | 45                              | [defects.md][defects]             |
| ruling stale        | 66        | 66                              | [stale-rulings.md][stale]         |
| object left         | 32        | 25 open, 7 settled by the delta | [departed-objects.md][departed]   |
| to judge            | 14        | 15 open, 1 closed at the head   | [to-judge.md][judge]              |
| Total               | 159       | 159                             |                                   |
| outside the records | not held  | 12                              | [outside-the-records.md][outside] |

Against the inventory: seven rows are settled by a delta (DR-0037:228, DR-0040:161, :165, :170,
DR-0041:65, :222, :249); no row moved; no row is gone; three classes changed (DR-0027:210 and
DR-0011:188 from defect to "to judge", DR-0051:72 from "to judge" to closed); one row left its unit
(DR-0011:183 is unit U1, because it does not rest on the choice about the six types).

### Counts by record

| Record                                                                                | Rows | Defect | Ruling stale | Object left | Settled by the delta | To judge | Closed |
| ------------------------------------------------------------------------------------- | ---- | ------ | ------------ | ----------- | -------------------- | -------- | ------ |
| [DR-0001](../decisions/dr-0001-immutability.md)                                       | 2    | 0      | 2            | 0           | 0                    | 0        | 0      |
| [DR-0002](../decisions/dr-0002-effect-five-layer.md)                                  | 3    | 0      | 2            | 1           | 0                    | 0        | 0      |
| [DR-0003](../decisions/dr-0003-effect-standardization.md)                             | 1    | 0      | 1            | 0           | 0                    | 0        | 0      |
| [DR-0004](../decisions/dr-0004-di-run-return.md)                                      | 4    | 2      | 0            | 0           | 0                    | 2        | 0      |
| [DR-0005](../decisions/dr-0005-scope-abstraction.md)                                  | 1    | 0      | 1            | 0           | 0                    | 0        | 0      |
| [DR-0006](../decisions/dr-0006-constructor-injection.md)                              | 2    | 0      | 2            | 0           | 0                    | 0        | 0      |
| [DR-0007](../decisions/dr-0007-exceptions-implementation.md)                          | 8    | 3      | 4            | 0           | 0                    | 1        | 0      |
| [DR-0008](../decisions/dr-0008-backports-integration.md)                              | 2    | 0      | 1            | 1           | 0                    | 0        | 0      |
| [DR-0009](../decisions/dr-0009-type-variable-management.md)                           | 7    | 0      | 6            | 0           | 0                    | 1        | 0      |
| [DR-0010](../decisions/dr-0010-async-processing.md)                                   | 6    | 4      | 1            | 1           | 0                    | 0        | 0      |
| [DR-0011](../decisions/dr-0011-observability-strategy.md)                             | 5    | 2      | 2            | 0           | 0                    | 1        | 0      |
| [DR-0014](../decisions/dr-0014-parallel-resolution.md)                                | 1    | 1      | 0            | 0           | 0                    | 0        | 0      |
| [DR-0015](../decisions/dr-0015-opentelemetry.md)                                      | 2    | 1      | 0            | 1           | 0                    | 0        | 0      |
| [DR-0016](../decisions/dr-0016-global-cache.md)                                       | 1    | 0      | 1            | 0           | 0                    | 0        | 0      |
| [DR-0017](../decisions/dr-0017-hkt-simulation.md)                                     | 1    | 0      | 0            | 1           | 0                    | 0        | 0      |
| [DR-0018](../decisions/dr-0018-graph-persistence.md)                                  | 3    | 2      | 1            | 0           | 0                    | 0        | 0      |
| [DR-0020](../decisions/dr-0020-enterprise-architecture.md)                            | 8    | 0      | 5            | 3           | 0                    | 0        | 0      |
| [DR-0021](../decisions/dr-0021-config-dsl-syntax-sugar.md)                            | 3    | 1      | 2            | 0           | 0                    | 0        | 0      |
| [DR-0022](../decisions/dr-0022-operator-overloading.md)                               | 3    | 0      | 3            | 0           | 0                    | 0        | 0      |
| [DR-0023](../decisions/dr-0023-result-type-definition.md)                             | 5    | 1      | 3            | 0           | 0                    | 1        | 0      |
| [DR-0025](../decisions/dr-0025-optional-dependencies.md)                              | 2    | 1      | 0            | 0           | 0                    | 1        | 0      |
| [DR-0026](../decisions/dr-0026-serialization-strategy.md)                             | 4    | 2      | 2            | 0           | 0                    | 0        | 0      |
| [DR-0027](../decisions/dr-0027-hook-contracts.md)                                     | 3    | 0      | 2            | 0           | 0                    | 1        | 0      |
| [DR-0028](../decisions/dr-0028-error-channel-policy.md)                               | 2    | 1      | 1            | 0           | 0                    | 0        | 0      |
| [DR-0029](../decisions/dr-0029-mapbackend-strategy.md)                                | 2    | 0      | 1            | 1           | 0                    | 0        | 0      |
| [DR-0030](../decisions/dr-0030-dependency-key-policy.md)                              | 1    | 1      | 0            | 0           | 0                    | 0        | 0      |
| [DR-0031](../decisions/dr-0031-field-capability-absorption.md)                        | 3    | 0      | 2            | 0           | 0                    | 1        | 0      |
| [DR-0032](../decisions/dr-0032-python-portability-boundary.md)                        | 3    | 2      | 0            | 1           | 0                    | 0        | 0      |
| [DR-0033](../decisions/dr-0033-dependency-cycle-policy.md)                            | 3    | 2      | 1            | 0           | 0                    | 0        | 0      |
| [DR-0034](../decisions/dr-0034-pipeline-dsl-specification.md)                         | 6    | 1      | 2            | 2           | 0                    | 1        | 0      |
| [DR-0035](../decisions/dr-0035-orchestration-adapter-contract.md)                     | 8    | 2      | 4            | 2           | 0                    | 0        | 0      |
| [DR-0036](../decisions/dr-0036-resource-limits-placement.md)                          | 12   | 1      | 6            | 3           | 0                    | 2        | 0      |
| [DR-0037](../decisions/dr-0037-ir-foundation-and-audit-envelope.md)                   | 9    | 3      | 3            | 1           | 1                    | 1        | 0      |
| [DR-0040](../decisions/dr-0040-package-topology-and-canonical-host-convergence.md)    | 7    | 1      | 2            | 0           | 3                    | 1        | 0      |
| [DR-0041](../decisions/dr-0041-mece-package-ontology-and-extension-modes.md)          | 12   | 0      | 3            | 5           | 3                    | 1        | 0      |
| [DR-0044](../decisions/dr-0044-architecture-checks-python.md)                         | 2    | 0      | 0            | 2           | 0                    | 0        | 0      |
| [DR-0050](../decisions/dr-0050-data-platform-companion-services.md)                   | 6    | 6      | 0            | 0           | 0                    | 0        | 0      |
| [DR-0051](../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md) | 6    | 5      | 0            | 0           | 0                    | 0        | 1      |
| Total                                                                                 | 159  | 45     | 66           | 25          | 7                    | 15       | 1      |

## Options and Recommendation

Every difference has the same two options: change the code until it does what the ruling says, or
amend the ruling until it says what the code does. For a departed object a third exists: remove the
sentence. The class of a row is the proposal between them, and its column "Reason" in the parts says
why the other option lost. Where the evidence cannot choose, the row is "to judge" and the unit
names what decides it.

The rows are grouped into 56 units of work, U1 to U56; the name of a unit is the value of the column
"Unit" in the parts. Rows are cited as record and line. The carrier Changes landed between
2026-11-28 and 2026-12-03.

### Repairs: the code changes (15 units, 41 rows)

The questions among the open points of this table (U3, U6, U10 and U12) were decided on 2026-11-17
([decisions][decisions]), and so was the question of U14: the two timeout limits leave.

| #   | Unit                                          | Rows                                              | What the repair would be                                                                                                                                       | What a caller sees                                                                                             | Open point                                                                           |
| --- | --------------------------------------------- | ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| U1  | scope events ask for listeners first          | DR-0011:183                                       | `scope_context_base` asks `has_listeners` before it builds the two scope events, as the other emit sites of the injector do                                    | Nothing                                                                                                        | None                                                                                 |
| U2  | safe encoder fallback                         | DR-0011:194; DR-0026:222, :224                    | The fallbacks of `serde/core.py` catch every `Exception` of `repr` and write no memory address                                                                 | The text for an unknown object changes, and a content hash over such an object with it                         | None                                                                                 |
| U3  | Injector.run boundary (typing, Result check)  | DR-0004:145, :149, :153; DR-0010:163              | Both `run` methods get a generic return type; the synchronous path refuses a value that is not a Result, as the asynchronous path does                         | A hand-built Computation whose effect returns a raw value raises `ContractError` where it returned the value   | DR-0004:153: is the ban on a nested Result a runtime guarantee or a rule for authors |
| U4  | dependency order determinism                  | DR-0010:148; DR-0014:116                          | Both `resolve_all` walk the dependencies sorted by name, as the compiled plan does                                                                             | Providers are constructed in one stable order                                                                  | None                                                                                 |
| U5  | async resolver: bridge and cancellation       | DR-0010:153, :156                                 | A synchronous provider given to `register` runs off the event loop; a failure cancels its sibling tasks                                                        | The thread such a provider runs on; no sibling completes after a failure                                       | DR-0010 gains one sentence on cancellation                                           |
| U6  | exception base contract (merge, bound, codes) | DR-0007:182, :188, :199, :201                     | `with_context` and `with_code` copy the error instead of calling its constructor; the limit errors bound their context; `ConfigError` gets a default code      | `ConfigError.code` is no longer `None`; both methods work on every class                                       | DR-0007:201: does `DI-CONTRACT-001` on the five limit errors count as published      |
| U7  | cycle diagnostics                             | DR-0033:189, :194, :199                           | The synchronous path emits `di.resolve.error` for a cycle; tests read the cycle context; the record's sentence on attribution is corrected                     | One more event on the synchronous path                                                                         | Finding O12 is the same emit path for a missing key                                  |
| U8  | dependency graph keys and export              | DR-0018:220, :227, :230; DR-0030:185              | Mermaid identifiers that cannot collide; statistics frozen in depth; `add_edge` checks its keys                                                                | The Mermaid identifiers change; a bad key fails when the edge is added                                         | None                                                                                 |
| U9  | governance profile on empty metadata          | DR-0034:281; DR-0035:292                          | `validate_metadata` checks the profile before it returns for an empty mapping                                                                                  | A pipeline without metadata gets the two missing-key issues under `governance`: warnings, errors with `strict` | None                                                                                 |
| U10 | one pipeline IR form and one audit envelope   | DR-0037:209, :216, :222                           | One digest for a pipeline; the emitted envelope carries the fields that pipeline-ir "Mandatory Audit Envelope" requires; `extra` cannot replace a required key | The emitted envelope gains fields; stored hashes may change                                                    | Which of the two IR forms stays                                                      |
| U11 | event run key fallback                        | DR-0035:308                                       | Without `event.id` an export gives no run key, or refuses                                                                                                      | The run identifiers of such exports                                                                            | The effect on Dagster was read from code, not run                                    |
| U12 | policy registry check and mirror              | DR-0034:286, :298, :305; DR-0035:297              | One kept check loads the registry strictly and compares the guide's mirror with it; or the two acceptance conditions leave the records                         | Nothing                                                                                                        | DR-0034:298: a generator or a parity check                                           |
| U13 | removed-name import contract                  | DR-0008:125; DR-0032:121, :123, :126; DR-0040:193 | The contract `no-removed-distribution` gains the names it lacks: the two forwarding namespaces of DR-0032 and the older retired names of DR-0040               | Nothing                                                                                                        | DR-0032:126 is held by task 5.5 of the lane's Change                                 |
| U14 | resilience errors and timeout limits          | DR-0036:332, :362                                 | A public breaker-open error under the framework `Error`; the two timeout limits and their two errors are wired or removed                                      | The new error is additive; removing two fields and two classes is public                                       | DR-0036:332: wire or remove                                                          |
| U15 | config object immutability                    | DR-0021:188                                       | `BaseConfig` refuses assignment once it is populated                                                                                                           | A caller that reassigns a field gets an error; no package subclasses `BaseConfig`                              | None                                                                                 |

### Owner decisions: the evidence cannot choose (9 units, 15 rows)

The nine units were decided on 2026-11-17 ([decisions][decisions]). For U18, the provider placement
rule, the experiment that was to decide cannot fail on this tree, and the rule was decided on what
the check found instead.

| #   | Unit                                      | Rows                                                            | The options                                                                                                                                                                                             | What decides it                                                                                                                                                                                                             | What a caller sees                                                                                                                                                    |
| --- | ----------------------------------------- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| U16 | hook emission never raises                | DR-0011:188; DR-0027:210; DR-0023:276; DR-0025:234; DR-0028:175 | Contain every `Exception` of a handler and log it, as the words of DR-0011, DR-0027 and DR-0028 say; or keep the six types and make that bound the invariant, as acceptance condition 2 of DR-0027 does | Whether an `OSError` or an arithmetic error raised in a handler is a failure of the sink, to be contained, or of business logic, to stay visible. The records say the first; the comment in `hooks/core.py` says the second | Under the first, a sink error that aborts `resolve` today is logged at debug level and lost. Under the second, nothing. Under both the three defect rows are repaired |
| U17 | Query IR Substrait claim                  | DR-0037:224                                                     | Build Substrait nodes; or restate pipeline-ir "Substrait-Based Logical Query IR" as target design                                                                                                       | Whether Substrait is wanted now: no manifest declares it and a kept test pins the placeholder                                                                                                                               | Nothing, or a new format of the query IR                                                                                                                              |
| U18 | provider code placement rule              | DR-0040:188; DR-0041:239                                        | The rule covers every vendor client; or backend bindings only                                                                                                                                           | The owner's reading of "wherever possible". The delta removes the one requirement that states the rule, so the answer goes into the two records                                                                             | Module paths, if code moves                                                                                                                                           |
| U19 | DI facade decision                        | DR-0031:193                                                     | Name the bound form `di.use` as allowed; or remove `DiContext`                                                                                                                                          | Kept tests and the changelog treat `di.use` as public, and no package uses it                                                                                                                                               | Removal is public                                                                                                                                                     |
| U20 | argument-check error channel              | DR-0004:156                                                     | A caller's argument mistake raises a built-in exception; or a framework error                                                                                                                           | Kept tests pin the built-in exceptions                                                                                                                                                                                      | The exception type, if it changes                                                                                                                                     |
| U21 | decorator signatures keep parameter types | DR-0009:199                                                     | Type the decorators that keep a signature with `ParamSpec`; or drop the sentence                                                                                                                        | A trial, not the owner: `safe` rewritten with a parameter specification and checked by the type checker                                                                                                                     | Types only                                                                                                                                                            |
| U22 | optional resolve telemetry                | DR-0025:237                                                     | Opt in at `optional/dependencies.py`; or drop the condition and retire `optional_with_hooks`                                                                                                            | Whether telemetry of optional resolution is wanted: the event has no consumer                                                                                                                                               | One more event, or one function less                                                                                                                                  |
| U23 | HTTP source retry loop                    | DR-0036:371                                                     | Express the status rule through the core retry; or exempt protocol-specific retry from the invariant                                                                                                    | A trial, not the owner: the rewrite must not make tenacity a hard dependency of `di-effect-data`                                                                                                                            | Nothing                                                                                                                                                               |
| U24 | Result and Effect acceptance conditions   | DR-0022:205; DR-0023:283                                        | Add the benchmarks and the property tests; or drop the conditions                                                                                                                                       | The records set no budget, and the benchmark guide lists no benchmark for `Result`                                                                                                                                          | Nothing                                                                                                                                                               |

### Held by a Change: not to be repeated (6 units, 13 rows)

| #   | Unit                         | Rows                                             | Held by                            | Gap                                                                                    |
| --- | ---------------------------- | ------------------------------------------------ | ---------------------------------- | -------------------------------------------------------------------------------------- |
| U25 | OpenMetadata REST emitter    | DR-0050:49, :117; DR-0051:59                     | `data-platform-companion-services` | The tier, the domain and the tier-name table of DR-0051:59 are named by neither draft  |
| U26 | DataHub removal              | DR-0050:54                                       | `data-platform-companion-services` | None                                                                                   |
| U27 | companion service proofs     | DR-0050:104                                      | `data-platform-companion-services` | None                                                                                   |
| U28 | OpenTelemetry plugin repairs | DR-0015:157; DR-0050:122                         | `data-platform-companion-services` | None                                                                                   |
| U29 | lineage namespaces           | DR-0050:125                                      | `data-platform-companion-services` | None                                                                                   |
| U30 | access model removal         | DR-0051:51, :53, :70, :100; DR-0051:72 is closed | `governance-access-model-removal`  | None left: the draft did not name the guide's sections, and they are withdrawn already |

The Change `dolphindb-adapter-repairs`, the third carrier, holds no row of the 159. It holds finding O4.

### Amendments: words change (25 units, 85 rows) and no work (1 unit, 5 rows)

Units U32 to U37 reverse or withdraw a rule that a record states. They were decided on 2026-11-17
([decisions 14 to 22][decisions-14-to-22]), each for the code, and judged again on 2026-11-28
(decision 22): U34 is reversed, and U32, U33, U35 and U36 gain code work.

On 2026-11-28 the 85 rows, with those of U17 and U19, were judged again by which side is the ideal
terminal state ([decisions][decisions]): for 52 of the 87 the record is amended, for 3 the
difference is gone, and 32 change code as well, in the items that the part lists. The column below
states the study's proposal of 2026-11-16.

| #   | Unit                                                   | Rows                                                                                   | What the amendment would say                                                                                                                                                                                      |
| --- | ------------------------------------------------------ | -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| U31 | accepted requirements on departed objects              | DR-0035:322 open; DR-0037:228, DR-0040:161, :165, :170, DR-0041:65, :222, :249 settled | Nothing for the seven once the Change lands. Open: a delta that removes or restates the worker-fabric requirement; DR-0035 loses its Temporal, Chronicle and Argo sentences; DR-0040 line 40 and DR-0041 line 202 |
| U32 | type parameters and the error bound (DR-0009, DR-0023) | DR-0009:177, :181, :185, :188, :193, :202; DR-0023:271                                 | DR-0009 accepts the type-parameter syntax of Python 3.12, which it rejects today, lists the eight registry names and drops the bound of `E`; DR-0023 line 87 says `E` is unbound                                  |
| U33 | DR-0020 layout and release train                       | DR-0020:230, :238, :243, :255, :259, :263, :266, appendix:46                           | The Decision names the nine packages and one release train; the extension index, the compatibility matrix and separately versioned packages leave                                                                 |
| U34 | DR-0036 wording                                        | DR-0036:342, :348, :352, :355, :360, :364, :366, :368, appendix:13                     | Resilience sits in the core, not in a perf package; the matrix lists the classes that exist; acceptance steps 1 and 2 are struck; the diagram is redrawn                                                          |
| U35 | DR-0037 wording                                        | DR-0037:150, :202, :226, :243                                                          | The IR is emitted evidence of what ran, not the execution path; shared IR types live in the core; the document-registry constraint leaves                                                                         |
| U36 | DR-0041 ontology and skeleton                          | DR-0041:233, :236, :251, :254, appendix:46, appendix:68                                | The record names today's owners or withdraws the kernel skeleton as a rule for the product; the four stratum names become vocabulary of its time; waves 1 and 5 are marked reversed                               |
| U37 | DR-0022 wording (operator algebra)                     | DR-0022:172, :201                                                                      | Choice is left-biased and associative, without an identity element; the three optional magic methods leave the appendix                                                                                           |
| U38 | package classification (DR-0040, DR-0041)              | DR-0040:177, :183; DR-0041:109, :246                                                   | The classification lives in the record's table only, or leaves; the track of `di-effect-governance` and `di-effect-cli` is ruled again; the two roles without a host leave                                        |
| U39 | capture boundary wording (DR-0023, DR-0028)            | DR-0023:266, :274; DR-0028:172                                                         | The records list the capture sites and the eight default types, where they say "only" and `Exception`                                                                                                             |
| U40 | scope wording (DR-0001, DR-0005)                       | DR-0001:218, :238; DR-0005:183                                                         | A scope write returns a new frozen context; the lock holds in the locked variants; "cleanup hooks" becomes disposal and the exit event                                                                            |
| U41 | DR-0034 and DR-0035 wording                            | DR-0034:290, :308; DR-0035:304, :313, :315, :319                                       | Each surface states its default strictness, where the records speak of CI; edges are sorted; adapters emit no hook event; the component table names what exists                                                   |
| U42 | DR-0007 wording                                        | DR-0007:190, :194, :207, :211                                                          | The context uses the map backend, not pyrsistent by name; no attrs on the error path; the depth rule admits the private shared base; the resolvers emit the error event                                           |
| U43 | DR-0002 layer map wording                              | DR-0002:202                                                                            | The map and wrapping helpers are layer-neutral; no check enforces direction inside the core, unless the Change adds the contract that its restated requirement asks for                                           |
| U44 | DR-0003 helper-library wording                         | DR-0003:182                                                                            | The requirement no longer names two helper libraries that no package uses                                                                                                                                         |
| U45 | DR-0006 collector wording                              | DR-0006:156, :161                                                                      | A marked private parameter is an explicit declaration; the signature is captured once per registration                                                                                                            |
| U46 | DR-0008 TOML row                                       | DR-0008:120                                                                            | The row reads: the standard library parser, or the loader where a file mapping is wanted                                                                                                                          |
| U47 | DR-0010 wording                                        | DR-0010:161, appendix:39                                                               | Exceptions propagate unchanged; the diagram names `run_sync_callable`. The layer-direction scenario that names `to_thread` needs a delta                                                                          |
| U48 | DR-0011 wording (sink-side encoding, debug logging)    | DR-0011:176, :196                                                                      | The core may log its own handler and cleanup failures at debug level; encoding happens at the sink                                                                                                                |
| U49 | DR-0016 wording (global cache scope)                   | DR-0016:127                                                                            | The global cache serves transient providers only                                                                                                                                                                  |
| U50 | DR-0017 wording (guideline pages left)                 | DR-0017:166                                                                            | The sentence that two guideline pages are tracked leaves                                                                                                                                                          |
| U51 | DR-0021 wording (config adapter)                       | DR-0021:177, :180                                                                      | The ban on custom parsers covers the core; the evidence states Pydantic 2 once                                                                                                                                    |
| U52 | DR-0026 wording (serde adapters)                       | DR-0026:248, appendix:55                                                               | The evidence names the orjson and msgpack helpers that exist; the diagram label names `optional/core.py`                                                                                                          |
| U53 | DR-0027 wording (hook taxonomy)                        | DR-0027:200, :204                                                                      | The taxonomy gains the three plan events; the scope payload carries binding names                                                                                                                                 |
| U54 | DR-0029 wording (map backend)                          | DR-0029:209, appendix:73                                                               | The fail-fast rule drops the typing companion; the performance table is cut or marked as history                                                                                                                  |
| U55 | DR-0031 wording (field absorption)                     | DR-0031:205, :211                                                                      | A bare type is shorthand for a key; a named key emits the same resolve events as a typed one                                                                                                                      |
| U56 | no work (record already amended)                       | DR-0002:221, :225; DR-0015:171; DR-0044:101, :103                                      | Nothing: each record already holds the change                                                                                                                                                                     |

### Units outside the records (12 rows: 9 units, and one row that needs nothing)

Rows O3, O5, O6, O7 and O11 were decided on 2026-11-17 ([decisions 14 to 22][decisions-14-to-22]).

| Rows         | Unit                                     | Proposed class                              | What it would take                                                                                                    | What a caller sees                                                 |
| ------------ | ---------------------------------------- | ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| O1           | hot-path example specs                   | defect in an example                        | The two example specs become valid under the strict compile, or the helpers pass `strict=False` and say why           | The example runs as written                                        |
| O2           | lower-bound issue without a conflict     | defect                                      | The issue is reported only when a value is lowered                                                                    | A pipeline that sets both values compiles under the strict default |
| O3           | SQL read mode name                       | defect                                      | The registry and the runner use one name for the read mode                                                            | One of `extract` and `fetch` stops being accepted                  |
| O4           | DolphinDB parameter path                 | defect, held by `dolphindb-adapter-repairs` | The draft's repair of how parameters reach a script                                                                   | The DolphinDB source and sink work against a real session          |
| O5           | SQL and DolphinDB steps without a runner | to judge                                    | The owner says whether a runner is owed, or the builders are for export only and the local runners refuse them        | A refusal where a step did nothing, or a step that runs            |
| O6           | default hook manager                     | to judge                                    | An injector defaults to the global manager, or the records say where a plugin is registered                           | A plugin registered globally receives injector events, or nothing  |
| O7           | Computation policy fields                | to judge                                    | The fields get a meaning that an injector applies, or DR-0002 and DR-0003 say that they are carried data              | A policy on a computation takes effect, or nothing                 |
| O8           | none                                     | no difference left                          | Nothing: the guide no longer lists the variables                                                                      | Nothing                                                            |
| O9, O10, O11 | benchmark documentation and coverage     | defects in the benchmarks; O11 to judge     | One line of the README; a benchmark that runs a computation; the concurrent benchmark's injector is chosen on purpose | Nothing                                                            |
| O12          | resolve error event for a missing key    | defect                                      | A resolve of an unregistered key emits `di.resolve.error`, on the emit path of U7                                     | One more event                                                     |

### The ten most serious rows

The order is the inventory's. It ranks by what a caller meets, not by class. Six of the ten were run
again at `2faf29360`, three of them by the maintainer too; the part [Experiments][experiments] lists
this study's runs.

1. DR-0027:210, with DR-0011:188. A sink that raises `OSError` aborts `Injector.resolve`. The class
   is "to judge" since check 3, because the code states the choice; the consequence stands. Run
   again by the maintainer and by this study.
2. DR-0034:281, with DR-0035:292. Under the profile `governance`, also with `strict`, a pipeline
   without metadata passes. Run again.
3. DR-0037:222, with DR-0037:216. A caller's `extra` replaces `pipeline.ir.hash` in the audit
   envelope, and the emitted envelope has none of the fields that the accepted requirement
   "Mandatory Audit Envelope" names. Run again.
4. DR-0026:224. The encoder writes a memory address into text that a content hash reads. Run again
   for the text; the digest was not computed again.
5. DR-0010:153. After a failure the sibling tasks run on; the inventory saw an instance created
   after its scope had exited. Not run again.
6. DR-0010:156. A synchronous provider given to `AsyncInjector.register` stalls the event loop. Not
   run again.
7. DR-0007:182. `with_context` and `with_code` raise `TypeError` on seven of the twelve concrete
   framework errors. Run again by the maintainer, which saw it on one class, and by this study on
   all seven.
8. DR-0004:149, with DR-0010:163. `Injector.run` returns 42 where `AsyncInjector.run` raises. Run
   again by the maintainer and by this study.
9. DR-0035:308. Without `event.id` every run of an event trigger gets the event name as run key and
   run identifier. Not run again.
10. DR-0014:116, with DR-0010:148. The order in which providers are constructed changes on the third
    run and from process to process. Not run again.

The inventory names four more: DR-0025:234, DR-0033:189, DR-0018:220 and DR-0026:222. Of the
findings outside the records, O2 and O3 would rank with these: under the default of the
orchestration compile a pipeline that sets both lower-bound values cannot be exported, and no value
of `sql.mode` for reading passes both validation and the runner.

## Risks

| Risk                                                                                                                                               | Impact | Required closure                                                                                                |
| -------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | --------------------------------------------------------------------------------------------------------------- |
| 129 rows rest on the inventory's checks and were not read or run again by this study                                                               | medium | Whoever takes up a unit runs its rows again first; each row names its check                                     |
| A row is taken up by its class without the owner's eye, and a repair changes behaviour that a caller relies on                                     | high   | The column "What a caller sees" is read before a unit is admitted; the changelog names each public change       |
| The seven settled rows reopen if a delta of the lane's Change is edited before it lands                                                            | low    | Check 1 is repeated when the Change lands                                                                       |
| Line numbers go stale as soon as a record is amended                                                                                               | low    | Rows are found by record and sentence; the numbers are those of `2faf29360`                                     |
| The hook decision is taken for the wrong reason: containing every exception hides a failing disk, and keeping the bound lets a log sink abort work | high   | Decision 1 of the part [Decisions][decisions]; the answer is written into DR-0011, DR-0027 and DR-0028 together |
| Two accepted requirements keep naming a Temporal worker namespace and `to_thread` after the Change lands                                           | medium | Decision 2 of the part [Decisions][decisions]: the lane's Change takes both deltas                              |
| The findings outside the records are the ones two rewrites happened to meet; others of their kind are not searched for                             | medium | None in this study: it lists what was met and reproduced                                                        |
| The proposals of a class come from one reading; another reader may class a row otherwise                                                           | medium | The owner's decision per unit; the fact columns hold regardless                                                 |

## Promotion Map

Every unit with a carrier is promoted: the Changes named below landed between 2026-11-28 and
2026-12-03, and U56 and O8 need no work. The table names the Change that took up each unit.

| Finding to promote                                    | Target surface                                                                                                                                                                                                                                                        | Required proof                                                                                                                             |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| U25 to U29                                            | The Change `data-platform-companion-services`                                                                                                                                                                                                                         | The draft's own service proofs. It, or the access draft, also has to own the tier and domain mapping of DR-0051:59                         |
| U30                                                   | The Change `governance-access-model-removal`                                                                                                                                                                                                                          | The modules and the three metadata keys are gone and the product tests pass                                                                |
| O4                                                    | The Change `dolphindb-adapter-repairs`                                                                                                                                                                                                                                | The draft's service test of the source and the sink                                                                                        |
| The seven settled rows of U31; row DR-0032:126 of U13 | The Change `tooling-core-runtime-convergence`: its delta specifications and its task 5.5                                                                                                                                                                              | The Change lands with those deltas; the retired script leaves                                                                              |
| The open row of U31; the scenario behind U47          | The Change `tooling-core-runtime-convergence`, by two deltas written on 2026-11-17 (decision 2)                                                                                                                                                                       | Specification validation; no accepted requirement names a Temporal worker namespace, nor `to_thread` until item 10 lands                   |
| U1 to U15; O1, O2, O3, O9, O10, O12                   | The Change `ruling-and-code-repairs`, admitted on 2026-11-28                                                                                                                                                                                                          | For each unit a test that fails on today's code and passes after it                                                                        |
| Items 1 to 28 of the judgment of 2026-11-28           | The Change `ruling-and-code-repairs`, by the groups of decision 21 ([decisions 14 to 22][decisions-14-to-22])                                                                                                                                                         | For each item a test that fails on today's code and passes after it, or, for a removal, its consumers passing on the form that replaces it |
| U16 to U24; O5, O6, O7, O11                           | Decided on 2026-11-17, except U18 and O5 ([decisions][decisions], [decisions 14 to 22][decisions-14-to-22]): the repairs go to the Change `ruling-and-code-repairs`, which U23 left on 2026-11-28 with item 1, the wording to the Change `decision-record-amendments` | The decision is written into the record that the unit names                                                                                |
| U32 to U55, and the record sentences of U31           | The Change `decision-record-amendments`, admitted on 2026-11-28                                                                                                                                                                                                       | The amended record passes the document checks; a row that the judgment of 2026-11-28 gave code work is amended after its item lands        |
| U56; O8                                               | None needed                                                                                                                                                                                                                                                           | None                                                                                                                                       |

## Open Questions

The twelve questions that stood here were decided on 2026-11-17 by the maintainer, under the owner's
delegation and by the rule the owner gave that day: such a question is decided by the rulings in
force and by what the governed repositories share, and is not sent back. The parts
[Decisions][decisions] and [Decisions 14 To 22][decisions-14-to-22] hold each decision with its
check, its reason and its carrier. The owner admitted on 2026-11-28 the Changes that carry the
decisions, and the judgment of that day that the first part also holds.

Left for the owner: any line of the decisions, which the owner may overturn.

## Review Triggers

- The Change `tooling-core-runtime-convergence` lands, or one of its delta specifications for the
  five capabilities is edited: check 1 is repeated. It landed on 2026-11-28, and check 1 has not
  been repeated since; the maintainer repeats it before group A of `ruling-and-code-repairs` begins.
- A record under `docs/decisions/` that holds a row is amended: its rows are resolved again.
- One of the five admitted Changes is changed, split or set aside.
- A file under `packages/` that a row cites changes.
- The owner overturns a line of the parts [Decisions][decisions] or [Decisions 14 To
  22][decisions-14-to-22].
- The ETHOS release that admits a deletion under `.config/ci/scripts` is bound (DR-0032:126).

## Experiments

The runs of this study, E1 to E20, are listed on the page [experiments.md][experiments], one line
each with what it tested and the finding it supports.

## What Was Not Checked

- 129 of the 159 rows were not read or run again by this study. They rest on the inventory's checks
  at `228d9c787` and on the fact that no Python, manifest or configuration file changed since. The
  30 rows that were read or run again carry a sentence that begins "Study:" in their column "How it
  was checked".
- Not installed in the check environment: the orchestrator SDKs (row DR-0035:308, and what the
  adapter formats return), the OpenTelemetry SDK (DR-0015:157, DR-0050:122) and the `immutables`
  package. No server ran: rows DR-0050:117, DR-0050:125 and DR-0051:59 and finding O4 are read from
  code, and the failure of the DolphinDB client is the finding of another study.
- No test suite, no Nox session, no benchmark and no type checker ran (rows DR-0009:199 and
  DR-0023:271; findings O9 to O11 were read, and the body of O11 was driven by a probe).
- The accepted requirements were not read whole for this study. Check 1 read the headings of all 59,
  the full text of the deltas of four capabilities and of the parts of the data-platform delta that
  a row names, and searched the 21 requirements that the delta leaves or modifies for the names of
  departed objects. The deltas of the Change's other capabilities were not read, and the Change was
  not validated.
- The inventory noted that ten files of the lane's content store were rewritten on 2026-11-15 by a
  process it could not name. This study did not look for it; its own runs wrote nothing there.
- The guides were read only where a row names a page. Whether every page of `docs/guides` agrees
  with the records is the work of the guide rewrites, not of this study.
- The notes of the second guide rewrite hold further remarks on the code that this study did not
  take up, among them a locked package, `memory-profiler`, that no manifest names.

[decisions]: ruling-and-code-differences/decisions.md
[decisions-14-to-22]: ruling-and-code-differences/decisions-14-to-22.md
[defects]: ruling-and-code-differences/defects.md
[departed]: ruling-and-code-differences/departed-objects.md
[experiments]: ruling-and-code-differences/experiments.md
[judge]: ruling-and-code-differences/to-judge.md
[outside]: ruling-and-code-differences/outside-the-records.md
[stale]: ruling-and-code-differences/stale-rulings.md
