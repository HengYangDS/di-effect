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
It holds decisions 1 to 13; [Decisions 14 To 22](decisions-14-to-22.md) holds the others.

- **Decided on 2026-11-17** by the maintainer, under the owner's delegation and by the rule the
  owner gave that day: a question of this kind is not sent back to the owner. It is decided by the
  rulings in force and by what the governed repositories share, and the owner admits or overturns
  the result.
- **Judged again on 2026-11-28.** The owner admitted that day five of the lane's six draft Changes,
  among them the two that carry most of these decisions, and asked that the rows of the amendments
  draft be judged again, one by one, by which side is the ideal terminal state rather than by what
  the code does today. The maintainer judged them, and the owner admitted the result as listed.
  [Judged Again On 2026-11-28](#judged-again-on-2026-11-28) holds it, and each entry that it changes
  says what changed.
- **Standing.** The owner admitted on 2026-11-28 the drafts `governance-access-model-removal`,
  `data-platform-companion-services`, `dolphindb-adapter-repairs`, `ruling-and-code-repairs` and
  `decision-record-amendments`, with what this page records, and the order in which they are carried
  out, which decision 21 states; `public-publication` stays a draft. The owner may still overturn
  any line. This page amends no decision record and changes no code: the Changes do.
- **Checked on 2026-11-17** at lane head `97324ddc7`, before each decision was written. The
  **Checked** line of each entry states what its search, probe or reading established at that
  commit, and a count in it is a count of the tree at that commit. A sentence that rests on reading
  says "read". The searches and probes and their output, which this page named file by file in its
  edition at the local, unpublished lane commit `64e6dffcb`, are kept under `g8-1/` in an ignored
  work folder of the maintainer and are not tracked.
- **Checked on 2026-11-28** at `dev` commit `eef7df71e`, for what that day's judgment changed, in
  the same form. Its readings and the results of its probes are kept under `rejudge-1128/` in the
  same folder.
- **Decided twice.** For three of the 22 the tree contradicted the fact that the first form of the
  decision rested on: 6, 10 and 15. The maintainer decided them again on what the check found, and
  each of the three entries says what changed.

## The Rulings That Decide

The sentences are the maintainer's wording for this study. R1 and R5 name rulings of the design of
the Change `tooling-core-runtime-convergence`: "No requirement without a product consumer" and
"Breaking release". R2 rests on its ruling "Records follow the product", which leaves a difference
between a record and the code to be decided afterwards, as an amended ruling or as a defect. R2 and
R4 took their present form on 2026-11-28 and R7 was added, from the owner's instruction of that day
that a difference is decided by the ideal terminal state, and from the rules on one source and on
fewer parts that the owner made binding on every repository between 2026-11-20 and 2026-11-25. R3,
R4, R6 and R7 stand under these words in no tracked file but this page; the proposal of
`ruling-and-code-repairs` asks for the failing test of R6.

- **R1.** No requirement without a product consumer. A statement that nothing in the kept product
  relies on goes, and code is not built to serve it. It returns with the consumer that needs it.
- **R2.** Records follow the product's ideal form. A difference is decided by which side is the
  ideal terminal state: where the code is, the record is amended; where the record is, the code is
  repaired; where neither is, both move to a third form. That the code's behaviour is deliberate and
  tested does not decide it. Until 2026-11-28 R2 read "where the code's behaviour is deliberate and
  tested, the record is amended"; decisions 7, 10 and 22 were taken under that form.
- **R3.** What is ruled and not built is target design: it is said as such and not built by a
  repair.
- **R4.** One source for one fact. What repeats it is derived from the source; a check that refuses
  a disagreement afterwards is not a source. Until 2026-11-28 R4 let a second carrier stay when it
  was compared with the source. Decisions 12 and 14 cited that form and decision 19 followed it; 14
  holds under the present form, and 12 and 19 changed.
- **R5.** 0.5.0 is a breaking release. A public name without a consumer leaves now.
- **R6.** A behaviour that a caller relies on and the code breaks is repaired, with a test that
  fails first.
- **R7.** Fewer parts. Of two forms that meet the same need, the one with fewer parts stays, and no
  part is built that only a future need uses; the design says where such a part would join.

A consumer is kept product code under `packages/`, an example, or a guide that instructs a reader to
use the thing. A module's own tests are no consumer. A consumer shows that a thing is used, not that
its form is the ideal one: a guide that teaches a form that the product does not need is rewritten
with it (items 1, 3, 4, 5 and 6 of the judgment of 2026-11-28).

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
  `layer-direction` "Governed Runtime Capabilities Use Canonical Owners Directly" names the bridge
  that the resolver uses: `run_sync_callable` until item 10 of the judgment of 2026-11-28 lands,
  `asyncio.to_thread` after it.
- **Reason.** A Change that restates these capabilities must not be archived leaving a requirement
  that names an object it knows is gone, and two delta edits cost less than a second Change. For
  the first requirement also R1: no kept package holds a Temporal helper.
- **Cost and boundary.** The modified requirement is restated whole, as the delta form asks, and
  one name changes. Its third scenario still speaks of repository validation and of a tracked
  exception allowlist; outside `docs/` and `openspec/` three lines name an allowlist, two of the
  secret scanner and one of a resource page. That scenario was not decided.
- **Changed on 2026-11-28.** The first form named `run_sync_callable` for good. Item 10 replaces it
  with the standard library's `asyncio.to_thread`, and the scenario follows in the lane of that
  item: by a commit of `tooling-core-runtime-convergence` while that Change is active, or by a delta
  of its own after it is archived.
- **Carrier.** The delta files of `package-isolation` and `layer-direction` in the Change, written
  on 2026-11-17; the new name with item 10 of `ruling-and-code-repairs`.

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
- **Extended on 2026-11-28.** Item 23 moves Layer 1, `Effect`, which lives in the module
  `runtime.effect` today, into a subpackage of its own, so that every layer of the contract is made
  of whole subpackages; the contract then names that subpackage, and DR-0002 cites the contract in
  place of its own map of the layers (U43). The maintainer judged the move possibly better, not
  surely: it moves an import path that one example and five pages use.
- **Carrier.** `.config/checks/import-linter/import-linter.toml` and DR-0044 in the Change; U43 in
  `decision-record-amendments`; U13 and item 23 in `ruling-and-code-repairs`.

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
- **Extended on 2026-11-28.** Item 21: the limit errors that stay derive from one public category,
  `ResourceLimitError`, directly under the framework `Error`, in place of their private base under
  `ContractError`; this follows from the reason above. No package, example or guide catches
  `ContractError` or the private base to find a limit error; the tuning guide catches the specific
  error.
- **Carrier.** `ruling-and-code-repairs`, unit U6 and item 21.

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
- **Cost and boundary.** Two public fields and two public error classes leave. The timeouts that the
  product enforces stay: the `timeout` of the two connection pools of `di-effect-adapters`, the lock
  helper of `di-effect-stdlib`, and the request and Kafka timeouts of `di-effect-data`. A caller who
  needs a deadline on its own work has the standard library's `asyncio.timeout`. A resolve deadline
  returns with the consumer that needs it.
- **Changed on 2026-11-28.** The first form also kept `with_timeout` and the `timeout_s` of `guard`
  in `runtime/resilience.py`; item 1 removes them with the other resilience patterns, and the tuning
  guide's example uses `asyncio.timeout`. The decision itself stands.
- **Carrier.** `ruling-and-code-repairs`, unit U14, with the guide page; the wording of DR-0036 in
  `decision-record-amendments`.

### 7. `di.use` And `DiContext` (U19)

- **Question.** Is the bound form allowed, or does `DiContext` leave?
- **Checked.** `DiContext` is named in its own module only. `di.use(` stands in no package module
  and in no example, and in four guide pages that instruct it: the glossary, the quick reference,
  the enterprise positioning page and the migration guide. Three test modules and the changelog name
  it too. The inventory had not read the guides. Read on 2026-11-28: `DiContext` only forwards to
  one `Injector`; `@di.pure`, beside it, is used by two modules of `di-effect-adapters`.
- **Alternative.** DR-0031 names the bound form as allowed (the first form of this decision).
- **Decision.** `DiContext` and `di.use` leave in 0.5.0, and the four guide pages teach the one
  form, an `Injector`. Which name `@di.pure` keeps is the design's.
- **Reason.** R7: a second way to do what an `Injector` does, which only forwards to one, is a part
  that no product code needs; that guides teach it shows that it is used, not that it is the ideal
  form (R2).
- **Cost and boundary.** A public name leaves; four guide pages and three test modules change.
  DR-0031 keeps its rule against a facade layer without an exception.
- **Changed on 2026-11-28.** The first form allowed the bound form because the guides teach it,
  under R2's first form. Judged again by the ideal form, item 5 removes it.
- **Carrier.** `ruling-and-code-repairs`, item 5; the wording of DR-0031 in
  `decision-record-amendments`, unit U19.

### 8. Substrait (U17)

- **Question.** Is the Substrait query IR built, or restated as target design?
- **Checked.** No manifest and no line of the lock names Substrait. The query IR records the format
  `substrait.logical.placeholder`, and a test pins it.
- **Alternative.** Build Substrait nodes.
- **Decision.** Not built. `pipeline-ir` "Substrait-Based Logical Query IR" leaves the accepted
  requirements as target design, by a delta of the amendments Change, and DR-0037 keeps one dated
  line that says so. The same delta reads the two other accepted requirements that carry Substrait
  in their heading: what the code does not build leaves them the same way, and what it builds stays.
  On 2026-11-28 this changed for one of the two; see below.
- **Reason.** R3.
- **Cost and boundary.** The two others are `data-platform` "Generic Multi-Source Fusion and
  Substrait Support" and `ir-governance` "Substrait Logical Boundary"; the deltas of the lane's
  Change name neither. Whether the DuckDB adapter meets the requirement of `data-platform` was not
  probed, so that requirement is read against the code before a word of it changes.
- **Changed on 2026-11-28.** Code now joins the decision, and the amendments Change's delta reads
  `ir-governance` alone. The query IR's format label, `substrait.logical.placeholder` today, names
  what the IR carries, with its test, and one line says where Substrait would join (item 24). The
  requirement of `data-platform` was read against the code: its sentence that asks for IR-first
  execution on DuckDB names a path that does nothing for a step that is not SQL and that no product
  runner uses, and the sentence leaves with that path (item 4). Group D restates that requirement
  once, for both edits: it removes the sentence and keeps what the code builds. This reading
  replaces the open point of the Cost bullet.
- **Carrier.** `decision-record-amendments`, unit U17: a delta for `pipeline-ir` and
  `ir-governance`, and a line in DR-0037; group D of `ruling-and-code-repairs`, items 4 and 24, for
  the code and for the requirement of `data-platform`.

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
- **Reason read again on 2026-11-28.** The maintainer read the reason again: it is R2's first form,
  and this decision was not among the rows judged again. The placement is also the ideal one by R2's
  present form: a domain package keeps the client of its own service, and `di-effect-adapters`
  depends on no domain, which the alternative would reverse. The decision stands.
- **Cost and boundary.** Whether each of the 33 sites names a distribution that its own package
  declares as an extra was not checked: the test finds out, and a site that fails it gets the
  extra or moves. `kafka` is loaded in `di-effect-adapters` and in `di-effect-orchestration`;
  whether one of the two is a second home, and which module of a domain package is a client and
  which a binding, is judged per module when the unit is taken up.
- **Carrier.** `ruling-and-code-repairs`, unit U18 in group A, for the contract and the test;
  `decision-record-amendments` for the wording of DR-0040 and DR-0041.
- **Taken up on 2026-11-29.** The maintainer, under the owner's delegation, put both checks in one
  test of the Change `import-contract-repairs`, `tests/unit/repository/test_vendor_imports.py`,
  with a third that every extra has a record in the package catalog of `di-effect-core`. The test
  derives the import roots from the manifests and the catalog, where an import-linter contract would
  have kept a second, hand-written list of them. The per-module judgement, in that Change's design:
  the clients of the orchestration, governance and observability services and the data engines
  stay. `di_effect_orchestration.stream.kafka` and `.rabbitmq` are bindings to brokers outside
  `di-effect-adapters`, which one example, three guides and the package README use; whether a
  pipeline connector of `di-effect-data` is a client or a binding is a reading this rule does not
  settle. Both go to group D, whose design puts each to the owner before anything changes.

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
- **Cost and boundary.** Types only. A decorator that changes the signature, such as `injectable`,
  is outside. `retry` could not be applied in the probe, because the optional `tenacity` is not
  installed in the check environment, and no type checker ran: the unit starts with the trial that
  the study named, `safe` rewritten and checked. A decorator that item 1 removes, such as `retry`,
  is not typed: it leaves.
- **Carrier.** `ruling-and-code-repairs`, unit U21.

### 12. HTTP Retry (U23)

- **Question.** Is the status rule of the HTTP source expressed through the core retry, or is
  protocol-specific retry exempt from the invariant of DR-0036?
- **Checked.** `RetryStrategy` has six fields: the attempts, the wait strategy (exponential or
  fixed), its minimum, maximum and multiplier, and the exception types to retry on. It has no
  predicate over an outcome, no jitter and no delay named by the server, and it needs the optional
  `tenacity`. The HTTP loop stops on a status set, backs off under a cap and adds jitter; it reads
  no `Retry-After` header. The core retry has no consumer today: no package module and no example
  imports it. Read on 2026-11-28: no package or example uses any of the nine resilience patterns of
  the core; the one guide that instructs one uses `with_timeout`; no other retry loop runs in the
  product.
- **Alternative.** One retry authority in the core, given the status rule as a predicate (the first
  form of this decision); or exempt protocol-specific retry.
- **Decision.** The core keeps no retry: the nine resilience patterns and the `resilience` extra
  leave in 0.5.0 (item 1), and the HTTP source keeps its own loop, the product's only retry.
- **Reason.** R1 and R7: the core retry has no consumer, and giving it one would build into it a
  predicate, jitter and a path without `tenacity` that the HTTP loop already has. With one retry
  loop in the product, R4 holds.
- **Cost and boundary.** The public names of the patterns leave. The tuning guide's example uses
  `asyncio.timeout`, and the page that says `tenacity` comes with the `resilience` extra says to
  install it. A shared retry returns with a second consumer, and its design says where it joins.
- **Changed on 2026-11-28.** The first form made the core retry the one authority and owed it three
  features. Judged again by the ideal form, item 1 reverses it, and unit U23 leaves the repairs.
- **Carrier.** `ruling-and-code-repairs`, item 1; the wording of DR-0036 in
  `decision-record-amendments`, unit U34.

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

## Judged Again On 2026-11-28

- **Question.** For each of the 85 rows that the study proposed to settle by amending the record
  (units U31 to U55), and for the rows of U17 and U19, which decisions 8 and 7 had settled for the
  record: which side is the ideal terminal state, the code, the record, or neither?
- **Asked.** The owner admitted the draft `decision-record-amendments` on 2026-11-28 on this
  condition, in place of its premise that the code's behaviour is deliberate and tested (R2's first
  form), and asked that the rows that flip be listed before any record changes.
- **How.** By R1 to R7 in their present form and by the product's meaning. Three agents that worked
  for the maintainer judged the rows in three groups; a fourth checked against `dev` at `eef7df71e`,
  by reading and by four probes, every row not judged for the code and ten of those that were.
- **Result.** 87 rows. For 52 the code is the ideal, and the record is amended. For 3 the difference
  is gone, because the record already says what the code does: DR-0040:161, DR-0040:170 and DR-0029
  appendix:73. For 7 the record is the ideal, and the code is repaired. For 25 neither is, and both
  move to a third form. The 32 rows of the last two kinds make items 1 to 24 below; four defects
  that the first group's probes found outside the 87 rows join them as items 25 to 28.
- **Checked.** Of the 35 rows not judged for the code, 23 held as judged; 9 had a fact wrong or
  missing (six missed a consumer, two a count, one the core's subpackages), and each verdict stood
  with the fact corrected in the table; 3 had a form in question, which the maintainer settled in
  items 14 and 22 on the checker's proposal, choosing the `ExceptionGroup` of item 22 between the
  two forms that the groups gave. The ten rows judged for the code that were checked held. The other
  42 had no second reader: a reader checks them before their records are amended.
- **Admitted.** The owner admitted the list as written on 2026-11-28, its 24 items with the four
  defects that join them, and overturned none.
- **Boundary.** An item whose design finds a consumer that the check missed goes back to the owner
  before it changes. A public name that an item removes leaves in 0.5.0, under the assumption of the
  Change `ruling-and-code-repairs`.
- **Carrier.** `ruling-and-code-repairs` for the items, by the groups of decision 21;
  `decision-record-amendments` for the 52 rows and for the wording of every record that an item
  changes, amended once, after the item lands.

In the column `Judged`, `record` means that the record is the ideal and the code is repaired, and
`neither` that both move to a third form.

| Item | Rows (unit)                          | Judged          | What changes                                                                                                                                                                                                                                                                                                                                                                                               | Group             |
| ---- | ------------------------------------ | --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------- |
| 1    | DR-0036:348, :352 (U34)              | neither         | The nine resilience patterns of the core and its `resilience` extra leave; the HTTP source keeps its own retry. The tuning guide uses `asyncio.timeout`, and the page that says `tenacity` comes with the extra says to install it. Decision 12 and the U34 row of decision 22 are reversed, and decision 6 is changed                                                                                     | C                 |
| 2    | DR-0026:248 (U52)                    | neither         | Serialization uses the standard `json` only; the orjson, msgpack and msgspec helpers and their extras leave                                                                                                                                                                                                                                                                                                | C                 |
| 3    | DR-0026 appendix:55 (U52)            | neither         | The `encode` hook and `serde/hooks.py` leave, and the global hook manager with them; the quick reference and the README of `di-effect-observability` give a plugin the manager of its injector. Decision 16 is changed                                                                                                                                                                                     | C                 |
| 4    | DR-0037:202, :226 (U35)              | neither; record | One pipeline IR form, the stored mapping. The core's typed IR, `IRRunner`, `translate_spec_to_ir`, `ParityHarness` and the IR methods of `DuckDBEngineAdapter` leave, with their two test modules; the guide's section on running from IR becomes target design, and the sentence of `data-platform` "Generic Multi-Source Fusion and Substrait Support" that asks for IR-first execution on DuckDB leaves | D                 |
| 5    | DR-0031:193 (U19)                    | record          | `DiContext` and `di.use` leave, and four guide pages are rewritten; which name `@di.pure` keeps is the design's. Decision 7 is reversed                                                                                                                                                                                                                                                                    | B                 |
| 6    | DR-0009:177, :185, :193, :202 (U32)  | neither         | The type-variable registry `types.py` leaves; each generic declares its own parameters with the syntax of Python 3.12, and the 21 classic type variables in 12 modules follow. The 12 package lines that import from `types.py`, the cheat sheet and the type-system page follow                                                                                                                           | C                 |
| 7    | DR-0023:274, DR-0028:172 (U39)       | record          | `IO.from_callable` and `BatchExecutor.execute_one` leave, or call the one capture entry; the design chooses                                                                                                                                                                                                                                                                                                | B                 |
| 8    | DR-0021:177 (U51)                    | record          | The hand-written `.env` parser leaves, and python-dotenv reads env files; the quant example and the setup of the service tests follow                                                                                                                                                                                                                                                                      | C                 |
| 9    | DR-0008:120 (U46)                    | neither         | TOML is read with `tomllib`; the wrapper that only reads leaves, and its six caller modules follow                                                                                                                                                                                                                                                                                                         | C                 |
| 10   | DR-0010 appendix:39 (U47)            | neither         | `asyncio.to_thread` replaces `run_sync_callable`, and the scenario of decision 2 follows                                                                                                                                                                                                                                                                                                                   | B                 |
| 11   | DR-0041:233 (U36)                    | neither         | `di_effect_core.config` folds into `di_effect_stdlib.config`, the empty `di_effect_stdlib.serialization` leaves, and DR-0041 states the core's scope and places `policy`                                                                                                                                                                                                                                   | C                 |
| 12   | DR-0027:200 (U53)                    | neither         | The event taxonomy is declared once, in a module under `events/`, and DR-0027 keeps no table of it; each of the three plan events gains a reader or leaves                                                                                                                                                                                                                                                 | C                 |
| 13   | DR-0036:364 (U34)                    | neither         | The singleton limit and the depth limit are each checked in one place, not once for each resolver                                                                                                                                                                                                                                                                                                          | B                 |
| 14   | DR-0034:290, DR-0035:304 (U41)       | neither         | Strictness has one declared default that every validating surface reads; a caller's `strict=` still overrides it, and a profile still declares which keys it requires                                                                                                                                                                                                                                      | D                 |
| 15   | DR-0034:308 (U41)                    | neither         | Edges are made canonical when the graph is built, so that two specs of one graph are equal; `deterministic_edges()` leaves, and the Airflow example uses `edges`                                                                                                                                                                                                                                           | D                 |
| 16   | DR-0035:319 (U41)                    | neither         | Metadata values are normalized once, where they enter; a blank required value counts as missing                                                                                                                                                                                                                                                                                                            | D                 |
| 17   | DR-0006:161 (U45)                    | record          | One dependency collector in place of three, and no global signature cache                                                                                                                                                                                                                                                                                                                                  | B                 |
| 18   | DR-0020:255 (U33)                    | neither         | The 17 version floors between the packages are derived from `VERSION` when a package is built, and no test compares them; the design tries the mechanism first                                                                                                                                                                                                                                             | E                 |
| 19   | DR-0016:127 (U49)                    | neither         | The global cache serves transient providers only, and its key loses the scope, which is constant                                                                                                                                                                                                                                                                                                           | B                 |
| 20   | DR-0023:266 (U39)                    | neither         | Safe capture takes every `Exception` but the framework `Error` by default, and every capture function can narrow it; the two package callers of `attempt` capture more                                                                                                                                                                                                                                     | C                 |
| 21   | DR-0007:207 (U42)                    | record          | The limit errors derive from one public `ResourceLimitError` directly under `Error`. Decision 5 is extended                                                                                                                                                                                                                                                                                                | C                 |
| 22   | DR-0005:183 (U40), DR-0011:176 (U48) | neither         | A provider declares its teardown, as a generator or context-manager provider; each scope has one `ExitStack` and runs every teardown, in reverse order of creation; several failures are raised as one `ExceptionGroup`, each with its own traceback. The core logs only a failure that it contains and cannot raise again, and the debug logging of `cleanup.py` leaves                                   | B, and C for logs |
| 23   | DR-0002:202 (U43)                    | neither         | `Effect`, Layer 1, moves into a subpackage of its own, and DR-0002 cites the contract `core-layers`; one example and five pages change an import path. Judged possibly better. Decision 3 is extended                                                                                                                                                                                                      | C                 |
| 24   | DR-0037:224 (U17)                    | neither         | The query IR's format label names what it carries, with its test; Substrait is still not built, and one line says where it would join. Decision 8 is extended                                                                                                                                                                                                                                              | D                 |
| 25   | none: a probe                        | defect          | `run_saga` does not compensate for an exception outside the eight types that it captures; item 20 repairs it                                                                                                                                                                                                                                                                                               | C                 |
| 26   | none: a probe                        | defect          | `transaction_scope` closes the session without a rollback on such an exception; item 20 repairs it                                                                                                                                                                                                                                                                                                         | C                 |
| 27   | none: a probe                        | defect          | A scope stops releasing its resources at the first `OSError`; item 22 repairs it                                                                                                                                                                                                                                                                                                                           | B                 |
| 28   | none: a probe                        | defect          | A scope calls `__exit__` on an object that it never entered; item 22 repairs it                                                                                                                                                                                                                                                                                                                            | B                 |

Two points did not flip. `choice` keeps no identity element (U37): its one consumer, an example,
picks one of two effects, nothing folds a sequence of effects, and an identity would need a sentinel
error in every error type. Of the two pipeline IR forms the stored mapping stays; item 4 removes the
other.

The accepted requirements follow the items: the sentence of `data-platform` "Generic Multi-Source
Fusion and Substrait Support" that asks for IR-first execution on DuckDB leaves with item 4, in a
restatement of that requirement by group D; `pipeline-ir` "Mandatory Audit Envelope" is restated to
the keys that the code emits (U10); the two other requirements that carry Substrait lose the claims
that the code does not build (decision 8); and the scenario of decision 2 names `asyncio.to_thread`
after item 10.

## Left For The Owner

- An item whose design finds a consumer that the check of 2026-11-28 missed: it comes back to the
  owner before it changes.
- Any line above or in [Decisions 14 To 22](decisions-14-to-22.md): the owner may overturn it, and
  its carrier then follows the owner's answer.
