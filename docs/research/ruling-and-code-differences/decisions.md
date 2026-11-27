---
subject: di-effect:research:ruling-and-code-differences:decisions
role: research
state: experimental
relations:
  part_of: README.md
---

# Ruling and Code Differences: Decisions

This page is part of the study
[Differences Between Rulings in Force and the Code](../ruling-and-code-differences.md): what was
decided about the questions that the study left open, and what each decision was checked against.

- **Decided on 2026-11-17** by the maintainer, under the owner's delegation and by the rule the
  owner gave that day: a question of this kind is not sent back to the owner. It is decided by the
  rulings in force and by what the governed repositories share, and the owner admits or overturns
  the result.
- **Standing.** Nothing here is admitted. The owner admits the Changes that carry these decisions
  and may overturn any line. This page amends no decision record and changes no code.
- **Checked on 2026-11-17** at lane head `97324ddc7`, before each decision was written. The
  **Checked** line of each entry states what its search, probe or reading established at that
  commit, and a count in it is a count of the tree at that commit. A sentence that rests on reading
  says "read". The searches and probes and their output, which this page named file by file in its
  edition at the local, unpublished lane commit `64e6dffcb`, are kept under `g8-1/` in an ignored
  work folder of the maintainer and are not tracked.
- **Decided twice.** For three of the 22 the tree contradicted the fact that the first form of the
  decision rested on: 6, 10 and 15. The maintainer decided them again on what the check found, and
  each of the three entries says what changed.

## The Rulings That Decide

The sentences are the maintainer's wording for this study. R1, R2 and R5 name rulings of the design
of the Change `tooling-core-runtime-convergence`: "No requirement without a product consumer",
"Records follow the product" and "Breaking release". R3, R4 and R6 stand under these words in no
tracked file but this page; the proposal of the draft `ruling-and-code-repairs` asks for the failing
test of R6.

- **R1.** No requirement without a product consumer. A statement that nothing in the kept product
  relies on goes, and code is not built to serve it. It returns with the consumer that needs it.
- **R2.** Records follow the product. Where the code's behaviour is deliberate and tested, the
  record is amended.
- **R3.** What is ruled and not built is target design: it is said as such and not built by a
  repair.
- **R4.** One authority for one fact. A second carrier is compared with it or leaves.
- **R5.** 0.5.0 is a breaking release. A public name without a consumer leaves now.
- **R6.** A behaviour that a caller relies on and the code breaks is repaired, with a test that
  fails first.

A consumer is kept product code under `packages/`, an example, or a guide that instructs a reader
to use the thing. A module's own tests are no consumer.

## Decisions

Each entry names the question, what was checked, the alternative that lost, the decision, its
reason, its cost and boundary, and the draft Change and unit that carry it. Unit numbers are the
study's.

### 1. Hook Failures (U16)

- **Question.** Does hook emission contain every exception of a handler, or is the bound of six
  types the invariant? Rows DR-0011:188 and DR-0027:210, and the three defect rows that waited with
  them: DR-0023:276, DR-0025:234 and DR-0028:175.
- **Checked.** The six types are `AttributeError`, `KeyError`, `LookupError`, `RuntimeError`,
  `TypeError` and `ValueError`: one tuple of `hooks/core.py`, caught at three sites (`call_hook`,
  `call_hook_collect` and the sampler of `emit_event`), each of which logs at debug level with the
  traceback. A second tuple of four types guards a plugin's `setup`, `teardown` and `manifest`. On
  Python 3.12.16, 3.13.18 and 3.14.10 `asyncio.CancelledError`, `KeyboardInterrupt` and `SystemExit`
  are no `Exception`, and a handler that raises one inside `try` and `except Exception` propagates
  it. No test pins that a type propagates from a handler: every `raise` statement inside a handler
  function of the test tree raises `RuntimeError`.
- **Alternative.** Keep the six types and amend DR-0011, DR-0027 and DR-0028 to that bound.
- **Decision.** Emission contains every `Exception` that a handler raises, logs it once with its
  traceback, and lets pass what is `BaseException` and not `Exception`: cancellation and
  interpreter exit.
- **Reason.** A hook observes, and an observer must not change the outcome of what it observes; the
  three records say so in words. A list of six types names what handlers happened to raise, not a
  property, and a seventh type from a telemetry handler fails the caller's operation.
- **Cost and boundary.** A handler's own mistake shows in the log and not as a failure.
  `MemoryError` and `RecursionError` are `Exception` and are contained too. The level of the log
  line and the second tuple, of plugin setup and teardown, are not named by the decision.
- **Carrier.** `ruling-and-code-repairs`, unit U16, with the three defect rows; the wording of the
  three records follows in `decision-record-amendments`.

### 2. The Two Requirements That Name Departed Objects (Question 2)

- **Question.** Does the lane's Change remove or restate the two requirements, or does a later
  Change?
- **Checked.** The orchestration package holds `contracts`, `patterns`, `platforms`, `runtime` and
  `stream`, and no `workers`. Under `packages/`, `examples/`, the root manifest and the lock the
  word `temporal` stands only where the encoder speaks of date values. No line under `packages/`
  names `to_thread`. `run_sync_callable` is defined in `concurrency/asyncio.py` and called by the
  asynchronous resolver.
- **Alternative.** A second Change after this one lands; the draft `decision-record-amendments`
  held both.
- **Decision.** The Change `tooling-core-runtime-convergence` takes both. `package-isolation`
  "Worker-Fabric Concepts Live In Worker-Owned Namespaces" is removed, and the scenario of
  `layer-direction` "Governed Runtime Capabilities Use Canonical Owners Directly" names
  `run_sync_callable`.
- **Reason.** A Change that restates these capabilities must not be archived leaving a requirement
  that names an object it knows is gone, and two delta edits cost less than a second Change. For
  the first requirement also R1: no kept package holds a Temporal helper.
- **Cost and boundary.** The modified requirement is restated whole, as the delta form asks, and
  one name changes. Its third scenario still speaks of repository validation and of a tracked
  exception allowlist; outside `docs/` and `openspec/` three lines name an allowlist, two of the
  secret scanner and one of a resource page. That scenario was not decided.
- **Carrier.** The delta files of `package-isolation` and `layer-direction` in the Change, written
  on 2026-11-17.

### 3. Import Contracts Between The Core Layers (Question 3; U13, U43)

- **Question.** Does the Change add the contracts that the restated requirement "Import Direction
  Follows Declared Contracts" asks for, or is the requirement narrowed to what the kept file
  checks?
- **Checked.** An experiment on a copy of the tree. The Nox session `imports` passes with the 2
  contracts of the kept file. With a third, a layer contract built from the layer map of DR-0002
  (`injector` over `registry` and `scope`, over `computation`, over `runtime.effect`, over `result`,
  all under `di_effect_core`), it passes and no contract breaks. Two controls: the same layers in
  reversed order break; and the stricter form in which `registry` and `scope` may not import each
  other breaks, because `scope` imports `registry`.
- **Alternative.** Narrow the requirement, and make the layering a unit of the repairs.
- **Decision.** The contract `core-layers` enters the kept import-linter file in this Change, so
  that requirement and check agree at landing.
- **Reason.** The experiment passes: the code has the direction that DR-0002 rules, and no
  requirement lands that the product does not meet.
- **Cost and boundary.** A layer is the subpackage that holds the modules DR-0002 names, which is
  wider than those modules. A subpackage that several layers use, such as `keys`, `graph`, `hooks`
  and the map helper under `runtime`, is in no layer. DR-0044 named the two contracts that the file
  declared; it names the third from the commit that adds it, because a record of a file follows the
  file. The requirement's sentence on retired packages is checked for five names; the names it
  lacks stay unit U13.
- **Carrier.** `.config/checks/import-linter/import-linter.toml` and DR-0044 in the Change; U43 in
  `decision-record-amendments`; U13 in `ruling-and-code-repairs`.

### 4. Nested Result And Argument Mistakes (Question 4; DR-0004:153, U20)

- **Question.** Is the ban on a nested Result a runtime guarantee or a rule for authors? Does a
  caller's argument mistake raise a built-in exception or a framework error?
- **Checked.** No constructor refuses a nested Result: the probe built four nested forms, and both
  `run` entry points return a nested `Success`. In `di-effect-core` 63 sites raise `TypeError` or
  `ValueError`; read one by one, 55 of them reject an argument. 56 sites raise a framework error,
  and 2 of them reject an argument: the two checks of `RetentionPolicy`, which raise `ContractError`
  and which two tests pin.
- **Alternative.** A payload check on every construction or on every run; a framework error for
  every argument mistake, which changes the 55 sites.
- **Decision.** The ban on a nested Result is a rule for authors, not a runtime guarantee: no
  constructor checks it. A caller's argument mistake raises the built-in `TypeError` or
  `ValueError`.
- **Reason.** A check on every construction is paid on every Result that is built and cannot hold
  for a value typed `Any`; the run boundary of unit U3 refuses a return that is not a Result, which
  is where a caller is protected. A mistake in calling is not a failure of running, and the Result
  channel and the framework errors carry the second.
- **Cost and boundary.** The framework side changes: the two checks of `RetentionPolicy` raise a
  built-in exception, and their two tests follow. Two groups stand beside the two sites. The 8
  sites that raise `ContractError` for the manifest of a plugin given to `HookManager.register`
  stay: a manifest is the contract between a plugin and the framework, and that error names its
  breach. Of the 15 `ConfigError` sites of `di-effect-stdlib`, 6 reject an argument of a
  configuration loader, and the unit classes them by one line: an argument of the wrong type or
  shape raises a built-in exception; a value that names something in the environment, a file, a
  format or a key, that is not found or cannot be read is a failure of running and keeps
  `ConfigError`. Outside the core the built-in side was counted and not
  read: 166 and 324 raise sites of the two types in the nine packages. No benchmark builds a
  Result on purpose (0 of the 11 name one), so the cost of a check is argued, not measured.
- **Carrier.** `ruling-and-code-repairs`: unit U3 for the boundary and unit U20 for the two sites.
  Acceptance condition 1 of DR-0004 is reworded in `decision-record-amendments`.

### 5. `DI-CONTRACT-001` On The Five Limit Errors (Question 5; DR-0007:201)

- **Question.** Does the code count as published on the five limit errors?
- **Checked.** At the last release tag, `v0.4.0`, `ContractError` declares `DI-CONTRACT-001`, and
  the five limit errors derive from a base under it and declare no code (read with `git show`). Six
  codes are declared at the head, one for each family: `DI-CONTRACT-001`, `DI-GRAPH-001`,
  `DI-INJECT-001`, `DI-REG-001`, `DI-OPT-001` and `DI-SCOPE-001`.
- **Alternative.** Keep one code for the five and say so in DR-0007.
- **Decision.** The code is published on the five, and it is wrong there. In 0.5.0 each limit error
  gets a code of its own, and the changelog names the change.
- **Reason.** One code names one failure, and a limit reached is not a contract broken.
- **Cost and boundary.** A caller that matches `DI-CONTRACT-001` to find a limit error stops
  finding it. Proposed, in the order of the fields of `ResourceLimits`: `DI-LIMIT-001` for
  `ResolutionDepthExceededError`, `DI-LIMIT-002` for `GraphSizeExceededError` and `DI-LIMIT-003`
  for `CacheSizeExceededError`. The family is new, because none of the six names a limit; its form
  is the one the list uses. The two timeout errors get no code: decision 6 removes them.
- **Carrier.** `ruling-and-code-repairs`, unit U6.

### 6. The Two Timeout Limits (Question 6; DR-0036:332)

- **Question.** Are the two timeout limits of `ResourceLimits` and their errors wired or removed?
- **Checked.** No package raises or catches `ResolutionTimeoutError` or `FactoryTimeoutError`. The
  two fields are read by the positive-value check and by `to_dict` only, and no example names them.
  One guide sets both fields in two code examples, `docs/guides/perf/resource-limits-tuning.md`; the
  same page says, in its table and in its section on timeouts, that the two bound nothing.
- **Alternative.** Wire both. An asynchronous resolve can be cancelled at a deadline; a
  synchronous factory cannot be interrupted, so its limit could only be read between steps.
- **Decision.** Both limits and their two errors are removed in 0.5.0, and the guide loses the two
  fields from its examples with the sentences that explain why they bound nothing.
- **Reason.** A declared limit that nothing enforces promises what the product does not do (R1,
  R5). The first form of this decision asked that no consumer set the fields. The one consumer
  found is a guide that itself says they do nothing, so no reader relies on them, and a caller
  who needs a deadline has the ones the product enforces.
- **Cost and boundary.** Two public fields and two public error classes leave. The timeouts that
  the product enforces stay: `with_timeout` and the `timeout_s` of `guard` in
  `runtime/resilience.py`, the `timeout` of the two connection pools of `di-effect-adapters`, the
  lock helper of `di-effect-stdlib`, and the request and Kafka timeouts of `di-effect-data`. A
  resolve deadline returns with the consumer that needs it.
- **Carrier.** `ruling-and-code-repairs`, unit U14, with the guide page; the wording of DR-0036 in
  `decision-record-amendments`.

### 7. `di.use` And `DiContext` (U19)

- **Question.** Is the bound form allowed, or does `DiContext` leave?
- **Checked.** `DiContext` is named in its own module only. `di.use(` stands in no package module
  and in no example, and in four guide pages that instruct it: the glossary, the quick reference,
  the enterprise positioning page and the migration guide. Three test modules and the changelog name
  it too. The inventory had not read the guides.
- **Alternative.** Remove `DiContext` in 0.5.0 and rewrite the four guide pages.
- **Decision.** A consumer uses the bound form, so DR-0031 names it as allowed.
- **Reason.** R2: the form is deliberate, tested and taught by the guides. R5 asks for a public
  name without a consumer, and a guide that instructs is one.
- **Cost and boundary.** DR-0031 keeps its rule against a facade layer and names one exception, the
  bound form that `di.use` returns. No package uses the form.
- **Carrier.** `decision-record-amendments`, unit U19.

### 8. Substrait (U17)

- **Question.** Is the Substrait query IR built, or restated as target design?
- **Checked.** No manifest and no line of the lock names Substrait. The query IR records the format
  `substrait.logical.placeholder`, and a test pins it.
- **Alternative.** Build Substrait nodes.
- **Decision.** Not built. `pipeline-ir` "Substrait-Based Logical Query IR" leaves the accepted
  requirements as target design, by a delta of the amendments Change, and DR-0037 keeps one dated
  line that says so. The same delta reads the two other accepted requirements that carry
  Substrait in their heading: what the code does not build leaves them the same way, and what it
  builds stays.
- **Reason.** R3.
- **Cost and boundary.** The two others are `data-platform` "Generic Multi-Source Fusion and
  Substrait Support" and `ir-governance` "Substrait Logical Boundary"; the deltas of the lane's
  Change name neither. Whether the DuckDB adapter meets the requirement of `data-platform` was not
  probed, so that requirement is read against the code before a word of it changes.
- **Carrier.** `decision-record-amendments`, unit U17: a delta for `pipeline-ir`, `data-platform`
  and `ir-governance`, and a line in DR-0037.

### 9. Telemetry Of Optional Resolution (U22)

- **Question.** Is telemetry of optional resolution wanted?
- **Checked.** `optional_with_hooks` has its definition and one test module. The event
  `di.optional.resolve` has its emitter and its tests. Neither stands in an example, a guide or an
  architecture page, and the observability plugins name resolve, computation and scope events and
  not this one.
- **Alternative.** Opt in at `optional/dependencies.py`, so that package code emits the event.
- **Decision.** No consumer reads the event: the condition leaves DR-0025, and
  `optional_with_hooks` retires in 0.5.0.
- **Reason.** R1 and R5.
- **Cost and boundary.** A public function and one event name leave. The event returns with a
  plugin that reads it.
- **Carrier.** `ruling-and-code-repairs`, unit U22, for the function; `decision-record-amendments`
  for the condition of DR-0025.

### 10. Provider Placement (U18)

- **Question.** Does the provider placement rule cover every vendor client, or backend bindings
  only? Rows DR-0040:188 and DR-0041:239.
- **Checked.** No package module imports a third-party distribution of the extras with an import
  statement (control: the same search finds the imports of `attrs`). A forbidden-import contract
  built from the vendor roots of the extras therefore passes, and so does a control that forbids
  them in all nine packages, `di-effect-adapters` among them. Every optional import goes through a
  string: `import_sdk` and the `require` helpers. A scan of those strings finds 33 sites that load a
  vendor client in four packages outside `di-effect-adapters`: `airflow`, `dagster`, `prefect`,
  `kafka` and `pika` in `di-effect-orchestration`; `datahub` and `openlineage` in
  `di-effect-governance`; `opentelemetry` in `di-effect-observability`; `dask`, `ray`, `deltalake`,
  `great_expectations` and `paramiko` in `di-effect-data`. Which roots count as a vendor client is
  the reading of the editing agent that worked for the maintainer.
- **Alternative.** Every vendor client moves to `di-effect-adapters`, which then depends on the
  service of every domain, and every domain package on it.
- **Decision.** The rule is stated for backend bindings: `di-effect-adapters` holds the bindings to
  databases, object stores, caches and brokers, and a domain package holds the client of the
  service that its domain is about. Two checks hold the wider discipline. The forbidden-import
  contract of the experiment enters the kept file, so that a vendor SDK is never imported with an
  import statement; and a test compares every string-named site with the extras of the manifest
  of the package it is in.
- **Reason.** R2: the placement is deliberate, and the two records already state it as a
  difference. The first form of this decision let an import contract decide. It cannot, because
  the imports it would judge are strings; it is kept all the same, because it passes today and
  fails on the first import statement of a vendor SDK.
- **Cost and boundary.** Whether each of the 33 sites names a distribution that its own package
  declares as an extra was not checked: the test finds out, and a site that fails it gets the
  extra or moves. `kafka` is loaded in `di-effect-adapters` and in `di-effect-orchestration`;
  whether one of the two is a second home, and which module of a domain package is a client and
  which a binding, is judged per module when the unit is taken up.
- **Carrier.** `ruling-and-code-repairs`, unit U18 in group A, for the contract and the test;
  `decision-record-amendments` for the wording of DR-0040 and DR-0041.

### 11. Decorator Signatures (U21)

- **Question.** Are the decorators that keep a signature typed with a parameter specification, or
  does the sentence leave DR-0009?
- **Checked.** 23 public decorator entry points, in `di-effect-core` and in
  `di-effect-orchestration`, `di-effect-data`, `di-effect-observability` and `di-effect-stdlib`, are
  typed with `Callable[..., X]` or a bare `Callable`. No package uses a parameter specification,
  while the packages' type-parameter lists show that the syntax is in use. A probe applied 11 of the
  23, and each kept the parameters of the decorated function at run time.
- **Alternative.** Drop the sentence from DR-0009.
- **Decision.** A decorator that keeps a signature is typed with `ParamSpec`. 23 erase today, so
  this is a unit of the repairs.
- **Reason.** A typed framework whose decorators erase parameter types defeats the type checker
  that the repository runs.
- **Cost and boundary.** Types only. A decorator that changes the signature, such as
  `injectable`, is outside. `retry` could not be applied in the probe, because the optional
  `tenacity` is not installed in the check environment, and no type checker ran: the unit starts
  with the trial that the study named, `safe` rewritten and checked.
- **Carrier.** `ruling-and-code-repairs`, unit U21.

### 12. HTTP Retry (U23)

- **Question.** Is the status rule of the HTTP source expressed through the core retry, or is
  protocol-specific retry exempt from the invariant of DR-0036?
- **Checked.** `RetryStrategy` has six fields: the attempts, the wait strategy (exponential or
  fixed), its minimum, maximum and multiplier, and the exception types to retry on. It has no
  predicate over an outcome, no jitter and no delay named by the server, and it needs the optional
  `tenacity`. The HTTP loop stops on a status set, backs off under a cap and adds jitter; it reads
  no `Retry-After` header. The core retry has no consumer today: no package module and no example
  imports it.
- **Alternative.** Exempt protocol-specific retry.
- **Decision.** One retry authority: the status rule becomes a predicate given to the core retry.
  What the core retry lacks is part of the unit, since the HTTP source is its consumer.
- **Reason.** R4.
- **Cost and boundary.** The unit owes the core retry a predicate, jitter and a path that works
  without `tenacity`, so that `di-effect-data` gains no hard dependency. A delay named by the
  server has no consumer today and is not built (R1).
- **Carrier.** `ruling-and-code-repairs`, unit U23.

### 13. Acceptance Conditions Of Result And Effect (U24), And The Identity Of Choice (U37)

- **Question.** Are the benchmarks and the property tests added, or do the conditions leave the
  records? Does choice have an identity element?
- **Checked.** `hypothesis` is in the group `test` of the root manifest and in the lock, and test
  files use it. No benchmark names `Result` or `Effect`, and the law tests name IO, Reader, State
  and Writer. `Effect` has no `empty`. A probe took two failing effects as candidates: each is a
  left identity and not a right one, because the error of the right operand replaces the error of
  the left; choice was associative on the five triples it tried, and left-biased.
- **Alternative.** Add the benchmarks; add an identity element with a sentinel error.
- **Decision.** The property tests of the laws are added. The benchmark conditions leave DR-0022
  and DR-0023. The claim that choice has an identity element leaves DR-0022.
- **Reason.** The property-test library is a test dependency already. No benchmark of these types
  exists, and the records set no budget. The code holds no element that satisfies the laws.
- **Cost and boundary.** Tests only. Property tests run when `DI_EFFECT_PROPERTY_TESTS=1` is set,
  as `CONTRIBUTING.md` says.
- **Carrier.** `ruling-and-code-repairs`, unit U24, for the tests; `decision-record-amendments`,
  units U24 and U37, for the conditions and the identity.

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
  manager is the channel for events that have no injector in scope: the encoder fallback and an
  optional import. The rule is written into the record that owns hooks, and the two pages are
  corrected. One repair follows from the rule: `AsyncInjector` takes a hook manager as `Injector`
  does, and both injectors expose the manager they emit to.
- **Reason.** A process-wide default would couple every injector of a process, and a framework
  that teaches explicit injection does not pass its own collaborator through a global. The repair
  is R6: the pages instruct a reader to observe an injector, and the check found that
  `AsyncInjector` takes a configuration only and that neither injector exposes its manager, so
  the events of an async injector have no public observer and tests reach the manager through a
  private attribute.
- **Cost and boundary.** A plugin is registered on the manager of the injector it observes. One
  argument and one read-only property are added, and no default changes.
- **Carrier.** `decision-record-amendments` for the rule in DR-0027; `ruling-and-code-repairs`,
  finding O6, for the two pages and the two injectors.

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
  reads that page as text already.
- **Alternative.** Generate the page.
- **Decision.** Compared by a test of the suite, as unit U12 says; not generated.
- **Reason.** A generator is a second tool with a command and a check mode for one table.
- **Cost and boundary.** A key added to the registry fails the test until the page names it.
  DR-0034 says "generated and never edited by hand"; that sentence is amended to say that the page
  is checked against the registry.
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
- **Decision.** Several, one for each capability that owns the behaviour, so that each lands and
  is proved alone. The draft stays one draft that lists the groups, and it is split when it is
  admitted. The groups follow the table below.
- **Order.** After the Change `tooling-core-runtime-convergence` lands: A, B, C, D. D follows C
  because units U14 and U23 both change `runtime/resilience.py`. A record that has both a repair
  and an amendment is amended once, after the repair.
- **Reason.** A unit that changes what a caller sees is proved and released with its own changelog
  line.
- **Cost and boundary.** Four admissions and four proofs in place of one.
- **Carrier.** `ruling-and-code-repairs`.

| Group                                | Where the code is                                                                                                                                                  | Units                                              |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------- |
| A: import contracts                  | `.config/checks/import-linter`; one test of the suite                                                                                                              | U13, U18                                           |
| B: resolution and the run boundary   | `di-effect-core`: injector, registry, scope and computation; the benchmarks                                                                                        | U1, U3, U4, U5, U7 with O12, U20, O7, O9, O10, O11 |
| C: errors, hooks and runtime helpers | `di-effect-core`: exceptions, hooks, serde, graph, optional and runtime; `BaseConfig` of `di-effect-stdlib`; the decorators of four more packages; two guide pages | U2, U6, U8, U14, U15, U16, U21, U22, U24, O6       |
| D: pipeline metadata, IR and export  | `di-effect-data`, `di-effect-adapters` and `di-effect-orchestration`; one example                                                                                  | U9, U10, U11, U12, U23, O1, O2, O3, O5             |

### 22. The Six Reversals Of The Amendments Draft (U32 To U37)

- **Question.** Do the six units that reverse or withdraw a rule give way to the code?
- **Decision.** Yes, each as the table says.
- **Reason.** R2: in each the code's behaviour is deliberate, and the record's words no longer fit
  it.
- **Checked.** One fact for each unit, in the table.
- **Cost and boundary.** Words only. The IR form that stays also settles the open point of unit
  U10 in the repairs.
- **Carrier.** `decision-record-amendments`.

| Unit | Decision                                                                                                                                                                                                  | Checked against the code                                                                                                                                                                                                           |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| U32  | The rejection of the type-parameter syntax is withdrawn from DR-0009, with the bound of the error type; DR-0023 says that the error type is unbound                                                       | The nine package manifests require Python `>=3.12,<3.15`; the packages use type-parameter lists; `class Result[E, T]` has no bound                                                                                                 |
| U33  | The extension index, the compatibility matrix and the separate versions leave DR-0020                                                                                                                     | 9 package manifests read their version from the one `VERSION` file; no tracked file is named for an extension index or a matrix                                                                                                    |
| U34  | DR-0036 places resilience in the core                                                                                                                                                                     | `runtime/resilience.py` is in `di-effect-core`; no package is named for performance                                                                                                                                                |
| U35  | DR-0037 calls the IR emitted evidence of what ran. Of the two pipeline IR forms the stored mapping stays: the one that `build_pipeline_ir` builds and `emit_pipeline_ir` stores and binds to the envelope | The compiler, the orchestration compile, two examples and the two governance helpers consume the stored mapping and its envelope; `IRRunner` alone consumes the typed `PipelineIR` of the core, and no package or example calls it |
| U36  | The kernel skeleton and the four stratum names of DR-0041 are withdrawn                                                                                                                                   | No module and no package is named after an anchor or a stratum; `tao` and `inscription` stand in no line under `packages/`                                                                                                         |
| U37  | Choice has no identity element                                                                                                                                                                            | The probe of decision 13                                                                                                                                                                                                           |

## Left For The Owner

- The admission of the Changes that carry the decisions: the draft `ruling-and-code-repairs`,
  split into the four groups of decision 21, and the draft `decision-record-amendments`.
- Any line above: the owner may overturn it, and its carrier then follows the owner's answer.
