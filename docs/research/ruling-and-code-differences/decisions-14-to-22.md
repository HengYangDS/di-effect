---
subject: di-effect:research:ruling-and-code-differences:decisions-14-to-22
role: research
state: experimental
relations:
  part_of: README.md
---

# Ruling and Code Differences: Decisions 14 To 22

This page continues the part [Decisions](decisions.md) of the study
[Differences Between Rulings in Force and the Code](../ruling-and-code-differences.md), in the same
form. The rulings that the decisions apply, the commits at which they were checked, the judgment of
2026-11-28 and what is left for the owner are on that page.

## Decisions

### 14. The Read Mode (O3)

- **Question.** Which name does the read mode of `sql.mode` keep?
- **Checked.** The registry's entry is an enum of `extract` and `execute`; the runner accepts
  `execute` and `fetch`. No consumer sets a read value: no line of the packages, the examples or the
  guides sets `sql.mode` to `extract` or to `fetch`, and the one value a guide sets is `execute`.
  The runner's name stands in two modules and in two error messages, and the tests set each of the
  two names.
- **Alternative.** The registry takes the runner's name.
- **Decision.** `extract` stays, and the runner's name gives way in 0.5.0.
- **Reason.** R4: the policy registry is the authority that validation reads.
- **Cost and boundary.** `fetch` stops being accepted by `resolve_sql_mode` and by `run_sql_step`,
  and the changelog names it.
- **Carrier.** `ruling-and-code-repairs`, finding O3.

### 15. `sql_step` And `dolphindb_step` (O5)

- **Question.** Is a runner owed for the two step builders?
- **Checked.** No package and no example calls the two builders; one guide instructs both. Both set
  the empty callable `_noop_step`. An export carries the declaration: the task of the export payload
  holds the resource identifier and the SQL or DolphinDB keys in its metadata, and the query IR of
  the payload holds the identifier. No module of the orchestration package reads one of those keys,
  and what an orchestrator would run for the task is the empty callable: the callable reference of
  the task names `_noop_step`, which the Airflow adapter takes from the compiled source and the
  DolphinScheduler script invokes.
- **Alternative.** Keep the builders and refuse a local run: the export would still succeed, and a
  refusal placed in the callable would show on the orchestrator only. Or bind the builders to a
  runner now, which is new product work with questions of its own, such as where the connection
  comes from on the orchestrator, and not a repair.
- **Decision.** Both builders leave the pipeline DSL in 0.5.0, with the section of the guide that
  instructs them and with the metadata keys that nothing reads. A typed SQL or DolphinDB step
  returns with the Change that binds it to a runner.
- **Reason.** R3 and R5. Run locally or exported, such a step reports success for work that was
  not done, and in a data pipeline that is data silently missing. The first form of this decision
  asked whether an exporter consumes the steps as declarations: it carries them, and nothing runs
  them.
- **Cost and boundary.** Two public builders leave, and a reader of the guide loses a form that
  never ran. `run_sql_step` of `di-effect-adapters` runs SQL; whether a step with a callable of
  its own that calls it replaces the removed section of the guide is the unit's, after it has run
  that form.
- **Carrier.** `ruling-and-code-repairs`, finding O5, in group D.

### 16. The Global Hook Manager (O6)

- **Question.** Does an injector default to the global hook manager?
- **Checked.** Probe: a plugin registered on the global manager receives nothing from `Injector()`
  and the two resolve events from `Injector(hooks=get_global_hooks())`. The callers of
  `get_global_hooks` in the packages are the optional-dependency hook and the encoder hook. Two
  pages register a plugin on the global manager and show no injector that is given it: the README of
  `di-effect-observability`, and the monitoring example of
  `docs/guides/reference/quick-reference.md`, whose comment promises tracing of dependency
  resolution. One page states the rule: `docs/guides/usage/application-patterns.md`.
- **Alternative.** An injector defaults to the global manager.
- **Decision.** An injector keeps its own manager unless it is given one, as today. The global
  manager leaves in 0.5.0: its two callers leave, the encoder hook with item 3 and the
  optional-dependency hook with decision 9, and no event is then left without an injector in scope.
  The two pages give the plugin the manager of the injector it observes. One repair follows from the
  rule: `AsyncInjector` takes a hook manager as `Injector` does, and both injectors expose the
  manager they emit to.
- **Reason.** A process-wide default would couple every injector of a process, and a framework
  that teaches explicit injection does not pass its own collaborator through a global. The repair
  is R6: the pages instruct a reader to observe an injector, and the check found that
  `AsyncInjector` takes a configuration only and that neither injector exposes its manager, so
  the events of an async injector have no public observer and tests reach the manager through a
  private attribute.
- **Cost and boundary.** A plugin is registered on the manager of the injector it observes. One
  argument and one read-only property are added, and no default changes. `get_global_hooks` leaves
  with the global manager.
- **Changed on 2026-11-28.** The first form kept the global manager as the channel for the encoder
  fallback and an optional import. With both of its callers gone, it has no consumer (R1), and
  DR-0027 keeps no rule for a global channel (U53).
- **Carrier.** `decision-record-amendments` for the rule in DR-0027; `ruling-and-code-repairs`,
  finding O6 and item 3, for the two pages, the two injectors and the global manager.

### 17. `Computation.metadata`, `policies` And `hooks` (O7)

- **Question.** Do the three fields get a meaning, or do they leave?
- **Checked.** In the nine packages and the examples `policies` is read once, in `Computation.map`;
  `hooks` and `metadata` of a computation are read in `map`, and `metadata` also in the class's own
  normalization. The two constructions of a `Computation` in package code pass none of the three. No
  guide sets one, and one guide says that nothing reads them.
- **Alternative.** Give the fields a meaning that an injector applies; or keep them as carried
  data and say so in DR-0002 and DR-0003.
- **Decision.** No field has a reader, so the three leave in 0.5.0.
- **Reason.** R1 and R5.
- **Cost and boundary.** Public: `metadata` is the third positional field of `Computation`.
  DR-0002 and DR-0003 call `Computation` the policy wrapper; their wording, and the guide pages
  that describe the fields, follow the code.
- **Carrier.** `ruling-and-code-repairs`, finding O7; the wording of DR-0002 and DR-0003 in
  `decision-record-amendments`.

### 18. The Concurrent Benchmark (O11)

- **Question.** May the concurrent benchmark assert one instance for the default injector?
- **Checked.** The default injector builds its scope manager without a lock. `ThreadSafeInjector`
  builds it with a re-entrant lock and looks the singleton up again under it. A probe with eight
  threads and a factory that sleeps 20 ms: in each of five rounds `Injector` constructed one
  instance per thread, and `ThreadSafeInjector` one. DR-0012 states the guarantee for the variant,
  and `test_threading_concurrent.py` asserts it.
- **Alternative.** State a guarantee for the default injector and add a lock.
- **Decision.** Singleton creation is not guarded in the injector that the benchmark drives, so
  the assertion leaves the benchmark.
- **Reason.** A benchmark asserts no guarantee that no record or requirement states, and DR-0012
  rules the opposite for the default injector.
- **Cost and boundary.** The guarantee for `ThreadSafeInjector` is stated and tested already, and
  nothing is added for it. Whether the benchmark then measures the variant or the unsupported case
  is the unit's choice.
- **Carrier.** `ruling-and-code-repairs`, finding O11.

### 19. The Guide's Mirror Of The Registry (Question 9)

- **Question.** Is the guide's mirror generated, or compared with the registry by a check?
- **Checked.** The mirror is `docs/guides/data-platform/appendix.md`; it names every one of the 171
  keys of the registry. No generator exists and no test compares the two. One test of the suite
  reads that page as text already. Read on 2026-11-28: every column of the page's table, key, scope,
  type, purpose and example, is a field of the registry's entry for the key.
- **Alternative.** Compare the page with the registry by a test of the suite (the first form of this
  decision); or generate the page.
- **Decision.** The table of keys leaves the page, which points to the registry instead; the page
  keeps its sections of rules.
- **Reason.** R4: a copy that a test compares with its source is a second carrier, not a derived
  one. A generator would derive the copy, but it is a second tool with a command and a check mode
  for one table (R7), and the registry already holds every column that the table repeats.
- **Cost and boundary.** A reader reads the keys in the registry's TOML rather than in a table; a
  description that a reader needs and the registry lacks goes into the registry's entry. The test
  that reads the page as text follows the page. DR-0034 says "generated and never edited by hand";
  that sentence is amended to say that the registry is the reference and no page mirrors it.
- **Changed on 2026-11-28.** The first form kept the page as a copy compared by a test. The owner
  admitted on 2026-11-28 that the copy is generated or removed, and the maintainer chose removal,
  for the reason above.
- **Carrier.** `ruling-and-code-repairs`, unit U12; DR-0034 in `decision-record-amendments`.

### 20. DR-0051:59 (Question 10)

- **Question.** Which draft owns the tier, the domain and the tier-name table?
- **Checked.** The OpenMetadata emitter names no tier and no domain; its payload carries one owner
  and the tags. The draft `data-platform-companion-services` rebuilds that request and sends owners
  and tags with the entity. The draft `governance-access-model-removal` puts the sending of owners
  and tags outside its scope.
- **Alternative.** The access draft owns the row.
- **Decision.** `data-platform-companion-services` owns the row.
- **Reason.** Its scope holds the code.
- **Cost and boundary.** One line in that draft's proposal. No behaviour is decided here.
- **Carrier.** `data-platform-companion-services`.

### 21. One Change Or Several (Question 12)

- **Question.** Do the repair units go into one Change or into several, and in which order?
- **Checked.** The path that the rows of each unit cite exists, and the package that holds it was
  read for each unit; the table below groups the units by package.
- **Alternative.** One Change for every unit.
- **Decision.** Several, one for each capability that owns the behaviour, so that each lands and is
  proved alone. The Change stays one proposal that lists the groups, and each group leaves it as a
  Change of its own when its work begins. The groups follow the table below; the items of the
  judgment of 2026-11-28 join them as the table of
  [Judged Again On 2026-11-28](decisions.md#judged-again-on-2026-11-28) says. The maintainer added
  a fifth group, E, for item 18, which no group held.
- **Order.** The Change `tooling-core-runtime-convergence` landed first, on 2026-11-28. Then, in the
  order of the five admitted Changes that the maintainer proposed and the owner admitted on
  2026-11-28: `governance-access-model-removal`; the groups of `ruling-and-code-repairs`, A, B, C,
  D, then E; `dolphindb-adapter-repairs`; `data-platform-companion-services`; and
  `decision-record-amendments` last. The maintainer placed E last because no group depends on it. A
  record that has both a repair and an amendment is amended once, after the repair.
- **Reason.** A unit that changes what a caller sees is proved and released with its own changelog
  line.
- **Cost and boundary.** Five proofs in place of one; the owner admitted the Change once.
- **Changed on 2026-11-28.** The first form split the draft when it was admitted, into four groups,
  and placed D after C because units U14 and U23 both changed `runtime/resilience.py`. With item 1
  that reason lapsed: U23 left the repairs, and U14 keeps only its timeout limits. The order is A,
  B, C, D, then E, and the design of each group names the files that it shares with another group
  before its work begins.
- **Carrier.** `ruling-and-code-repairs`.

| Group                                | Where the code is                                                                                                                                                                                | Units                                              |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------- |
| A: import contracts                  | `.config/checks/import-linter`; one test of the suite                                                                                                                                            | U13, U18                                           |
| B: resolution and the run boundary   | `di-effect-core`: injector, registry, scope and computation; the benchmarks                                                                                                                      | U1, U3, U4, U5, U7 with O12, U20, O7, O9, O10, O11 |
| C: errors, hooks and runtime helpers | `di-effect-core`: exceptions, hooks, serde, graph, optional and runtime; `BaseConfig` of `di-effect-stdlib`; the decorators of four more packages; the guide pages that the units and items name | U2, U6, U8, U14, U15, U16, U21, U22, U24, O6       |
| D: pipeline metadata, IR and export  | `di-effect-data`, `di-effect-adapters` and `di-effect-orchestration`, with the typed IR of the core; one example                                                                                 | U9, U10, U11, U12, O1, O2, O3, O5                  |
| E: packaging                         | the manifests of the nine packages and their build                                                                                                                                               | none; item 18                                      |

### 22. The Six Reversals Of The Amendments Draft (U32 To U37)

- **Question.** Do the six units that reverse or withdraw a rule give way to the code?
- **Decision.** As the table says. U37 gives way to the code. U32, U33, U35 and U36 keep the
  direction of their first form, and each gains code work, an item of the judgment of 2026-11-28.
  U34 is reversed: resilience leaves the core rather than being placed in it.
- **Reason.** R2. Judged again row by row on 2026-11-28, the code is the ideal for U37; each of the
  other five has rows for which the code is not the ideal, and those rows are items of that
  judgment.
- **Checked.** One fact for each unit, in the table, at the commit of 2026-11-17; the judgment of
  2026-11-28 checked its rows at `eef7df71e`.
- **Cost and boundary.** U37 changes words only. The other five change words and code, and each of
  their records is amended once, after its items land. The IR form that stays also settles the open
  point of unit U10 in the repairs.
- **Changed on 2026-11-28.** The first form gave way to the code in all six, under R2's first form,
  and called the six words only.
- **Carrier.** `decision-record-amendments`; the items in `ruling-and-code-repairs`.

| Unit | Decision                                                                                                                                                                                                                                                                                                                                                            | Checked against the code                                                                                                                                                                                                           |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| U32  | DR-0009 accepts the type-parameter syntax and withdraws the type-variable registry with its rule of one shared binding; variance is inferred; DR-0009 and DR-0023 say that the error type is unbound. Code: item 6                                                                                                                                                  | The nine package manifests require Python `>=3.12,<3.15`; the packages use type-parameter lists; `class Result[E, T]` has no bound                                                                                                 |
| U33  | The extension index, the compatibility matrix and the separate versions leave DR-0020. Code: item 18                                                                                                                                                                                                                                                                | 9 package manifests read their version from the one `VERSION` file; no tracked file is named for an extension index or a matrix                                                                                                    |
| U34  | Reversed: DR-0036 says that the core holds no resilience pattern until a consumer needs one, and where one would join. Code: items 1 and 13                                                                                                                                                                                                                         | `runtime/resilience.py` is in `di-effect-core`; no package is named for performance; on 2026-11-28 no package or example used any of its nine patterns                                                                             |
| U35  | DR-0037 keeps "all IR work is extension-level" and calls the IR the canonical record of the spec, emitted at every compile as evidence and as the input of projections, not an execution path. Of the two pipeline IR forms the stored mapping stays: the one that `build_pipeline_ir` builds and `emit_pipeline_ir` stores and binds to the envelope. Code: item 4 | The compiler, the orchestration compile, two examples and the two governance helpers consume the stored mapping and its envelope; `IRRunner` alone consumes the typed `PipelineIR` of the core, and no package or example calls it |
| U36  | The kernel skeleton and the four stratum names of DR-0041 are withdrawn, and DR-0041 states the core's scope. Code: item 11                                                                                                                                                                                                                                         | No module and no package is named after an anchor or a stratum; `tao` and `inscription` stand in no line under `packages/`                                                                                                         |
| U37  | Choice has no identity element                                                                                                                                                                                                                                                                                                                                      | The probe of decision 13; on 2026-11-28 choice was associative on 125 triples                                                                                                                                                      |
