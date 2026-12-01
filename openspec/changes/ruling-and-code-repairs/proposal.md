# Proposal: Repair The Code Where It Breaks A Ruling In Force

## Why

The study `docs/research/ruling-and-code-differences.md` classed on 2026-11-16 the 159 places where a
decision record states that the code does not do what the record rules. For 41 rows in 15 units its
proposal is that the code gives way: the ruling states a behaviour a caller relies on, and the code
breaks it. The gravest, with what the study or the maintainer ran again:

- Under the profile `governance`, also with `strict`, a pipeline without metadata passes validation
  (DR-0034, DR-0035; run again).
- A caller's `extra` replaces `pipeline.ir.hash` in the audit envelope, and the emitted envelope has none
  of the fields that the accepted requirement "Mandatory Audit Envelope" names (DR-0037; run again).
- The encoder fallback writes a memory address into text that a content hash reads (DR-0026; run again
  for the text).
- `Injector.run` returns a raw value where `AsyncInjector.run` raises `ContractError` (DR-0004, DR-0010;
  run again).
- `with_context` and `with_code` raise `TypeError` on seven of the twelve concrete framework errors
  (DR-0007; run again).
- After a failure the asynchronous resolver lets sibling tasks run on, and a synchronous provider given
  to `AsyncInjector.register` stalls the event loop (DR-0010; the inventory's run, not repeated).
- The order in which providers are constructed changes between runs and processes (DR-0010, DR-0014; the
  inventory's run, not repeated).

The study also reproduced twelve product findings that no record states. Six of them are defects without
a carrier; two rank with the rows above: a pipeline that sets both lower-bound values cannot be exported
under the default strictness although the values do not conflict, and no value of `sql.mode` for reading
passes both validation and the runner (both run again by the maintainer).

Of the 45 rows classed as defects, 13 have a carrier: two draft Changes and task 5.5 of the Change
`tooling-core-runtime-convergence`. The other 32 have none, and neither have the six findings: 29 of them
are in the 15 units of this Change, and the three that waited with the hook decision entered it on
2026-11-17. A defect that only a study names is forgotten when the study is.

On 2026-11-17 the questions that the study left open were decided by the maintainer, under the owner's
delegation and by the owner's rule of that day that such a question is decided by the rulings in force
and not sent back. On 2026-11-28 the owner admitted this Change, and the 85 rows that the study proposed
to settle by amending the record, with those of U17 and U19, were judged again by which side is the ideal
terminal state: for 32 of the 87 the code changes too. They make items 1 to 24, and four defects that the
probes of that judgment found make items 25 to 28. The page
`docs/research/ruling-and-code-differences/decisions.md` holds each item and decisions 1 to 13, and
`decisions-14-to-22.md` beside it decisions 14 to 22, each with its check, its reason and its boundary;
the decision and item numbers below are theirs.

The Change stays one proposal that lists the groups at the end of the next section. Each group leaves it
as a Change of its own, with its requirements, design and tasks, when its work begins (decision 21).

## What Changes

The unit numbers are the study's; each unit names its rows there.

- Scope events ask for listeners before they are built (U1).
- The encoder fallbacks never fail and write no memory address (U2).
- Both `run` methods have one boundary: a generic return type, and a refusal of a value that is not a
  Result (U3). The ban on a nested Result stays a rule for authors: no constructor checks it (decision 4).
- Dependencies are resolved in one stable order (U4).
- The asynchronous resolver runs a synchronous provider off the event loop through `asyncio.to_thread`,
  which replaces `run_sync_callable` (item 10), and cancels sibling tasks after a failure (U5).
- `with_context` and `with_code` work on every framework error, the limit errors bound their context, and
  `ConfigError` has a default code (U6). Each limit error that stays gets a code of its own in place of
  `DI-CONTRACT-001`, which the five report in the released 0.4.0 (decisions 5 and 6), and they derive
  from one public `ResourceLimitError` directly under `Error` (item 21).
- A cycle on the synchronous path emits the resolve error event, and so does a resolve of an
  unregistered key (U7, finding O12).
- The dependency graph exports Mermaid identifiers that cannot collide, freezes its statistics in depth
  and checks its keys when an edge is added (U8).
- The governance profile is checked on empty metadata (U9).
- A pipeline has one digest: the typed IR path leaves (item 4). The emitted audit envelope keeps the keys
  that the code writes, `pipeline-ir` "Mandatory Audit Envelope" is restated to them, and the parameters
  `extra`, `query_physical_hash`, `engine_target` and `engine_version` leave, so that no caller replaces
  a required key (U10). The form that stays is the stored mapping, the one that `build_pipeline_ir`
  builds and `emit_pipeline_ir` stores (decision 22).
- An export without `event.id` gives no run key, or refuses (U11).
- One kept check loads the policy registry strictly. The guide's table of the registry's keys leaves the
  page, which points to the registry (U12, decision 19).
- The import contract for removed names gains the names it lacks (U13); the retired script of row
  DR-0032:126 stays with task 5.5 of the Change `tooling-core-runtime-convergence`.
- The two timeout limits of `ResourceLimits` and their two errors leave in 0.5.0, with the two fields in
  the examples of the tuning guide: nothing enforces them (U14, decision 6).
- A populated configuration object refuses assignment (U15).
- Hook emission contains every `Exception` that a handler raises, logs it once with its traceback, and
  lets pass what is `BaseException` and not `Exception`. The three defect rows that waited with this
  question enter with it (U16, decision 1).
- A caller's argument mistake raises the built-in `TypeError` or `ValueError`: the two checks of
  `RetentionPolicy`, which raise `ContractError` today, follow (U20, decision 4). The manifest checks of
  `HookManager.register` keep `ContractError`, and six checks of the configuration loaders are classed
  by the line that decision 4 draws.
- The public decorators that keep a signature are typed with a parameter specification; 23 erase the
  parameter types today (U21, decision 11). A decorator that item 1 removes, such as `retry`, leaves
  instead.
- `optional_with_hooks` and its event `di.optional.resolve` retire in 0.5.0: no consumer reads the event
  (U22, decision 9).
- Property tests state the laws of Result and Effect (U24, decision 13).
- Outside the records: a lower-bound issue is reported only when a value is lowered (O2); the read mode
  of `sql.mode` is `extract`, the registry's name, and the runner's `fetch` gives way in 0.5.0 (O3,
  decision 14); the hot-path example compiles as written (O1); the benchmark page and the benchmarks
  agree (O9, O10).
- The README of `di-effect-observability` and the monitoring example of the quick reference give the
  hook manager to the injector that the plugin observes. `AsyncInjector` takes a hook manager as
  `Injector` does, and both expose the manager they emit to (O6, decision 16).
- `Computation.metadata`, `policies` and `hooks` leave in 0.5.0: nothing reads them (O7, decision 17).
- The concurrent benchmark stops asserting one instance for the default injector, which does not guard
  singleton creation for threads (O11, decision 18).
- No package imports an optional vendor SDK with an import statement, and every module loaded by a
  literal name belongs to a distribution that its own package declares: one test checks both,
  derived from the manifests and the package catalog, in place of the forbidden-import contract that
  decision 10 named (U18, decision 10; group A, amended 2026-11-29).
- `sql_step` and `dolphindb_step` leave the pipeline DSL in 0.5.0, with the guide section that
  instructs them and the metadata keys that nothing reads: no runner executes them, locally or
  exported (O5, decision 15).
- From the judgment of 2026-11-28, with the form that each item takes on the page `decisions.md`:
  - Parts that the product does not use leave: the nine resilience patterns of the core and its
    `resilience` extra, while the HTTP source keeps its own retry (item 1, which reverses decision 12);
    the orjson, msgpack and msgspec helpers and their extras (item 2); the `encode` hook,
    `serde/hooks.py` and the global hook manager (item 3); the typed pipeline IR of the core with
    `IRRunner`, `translate_spec_to_ir`, `ParityHarness` and the IR methods of `DuckDBEngineAdapter` (item
    4); `DiContext` and `di.use` (item 5, which reverses decision 7); the type-variable registry
    `types.py` (item 6); `IO.from_callable` and `BatchExecutor.execute_one`, or they call the one capture
    entry (item 7); the hand-written `.env` parser (item 8); the TOML wrapper that only reads (item 9);
    `run_sync_callable` (item 10); `di_effect_core.config`, folded into `di_effect_stdlib.config`, and
    the empty `di_effect_stdlib.serialization` (item 11); the event taxonomy is declared once, and each
    of the three plan events gains a reader or leaves (item 12).
  - One source for one fact: the singleton and depth limits are each checked in one place (item 13);
    strictness has one declared default that `strict=` overrides (item 14); edges are canonical when the
    graph is built (item 15); metadata values are normalized once, and a blank required value counts as
    missing (item 16); one dependency collector, and no global signature cache (item 17); the version
    floors between the packages are derived from `VERSION` when a package is built (item 18); the global
    cache keys transient providers only (item 19).
  - Semantics: safe capture takes every `Exception` but the framework `Error`, and every capture function
    can narrow it (item 20), which repairs the compensation of `run_saga` and the rollback of
    `transaction_scope` (items 25 and 26); the limit errors have a public category (item 21); a provider
    declares its teardown, each scope runs every teardown in reverse order of creation, and several
    failures are raised as one `ExceptionGroup` (item 22), which repairs items 27 and 28.
  - Structure: `Effect` moves into a subpackage of its own (item 23); the query IR's format label names
    what it carries (item 24).
- Every unit lands with a test that fails on today's code and passes after it. An item that removes a
  part lands with the tests and examples of its consumers passing on the form that replaces it.

The groups (decision 21):

- A, import contracts (`.config/checks/import-linter` and one test of the suite): U13, U18. It left
  this proposal as the Change `import-contract-repairs`, archived on 2026-11-29.
- B, resolution and the run boundary (`di-effect-core`: injector, registry, scope and computation; the
  benchmarks): U1, U3, U4, U5, U7 with O12, U20, O7, O9, O10, O11; items 5, 7, 10, 13, 17, 19, 27, 28,
  and item 22 for the scope. It left this proposal as the Change `resolution-and-run-boundary-repairs`
  on 2026-11-29.
- C, errors, hooks and runtime helpers (`di-effect-core`: exceptions, hooks, serde, graph, optional and
  runtime; `BaseConfig` of `di-effect-stdlib`; the decorators of four more packages; the guide pages that
  the items name): U2, U6, U8, U14, U15, U16, U21, U22, U24, O6; items 1, 2, 3, 6, 8, 9, 11, 12, 20, 21,
  23, 25, 26, and item 22 for the logging. It left this proposal as the Change
  `error-hook-and-runtime-helper-repairs` on 2026-11-30.
- D, pipeline metadata, IR and export (`di-effect-data`, `di-effect-adapters` and
  `di-effect-orchestration`, with the typed IR of the core; one example): U9, U10, U11, U12, O1, O2, O3,
  O5; items 4, 14, 15, 16, 24; and the two entries of U18's per-module judgement that group A deferred,
  the broker bindings of `di_effect_orchestration.stream` and the pipeline connectors of
  `di-effect-data`, each put to the owner before it changes (decision 10). It left this proposal as
  the Change `pipeline-metadata-ir-and-export-repairs` on 2026-11-30, without the two entries of
  U18, which wait on the owner: an answer brings an entry into that Change by an amendment before it
  lands, and otherwise each becomes a Change of its own. The owner answered the first entry on
  2026-11-30: the broker bindings move to `di-effect-adapters`, which that Change carries. The
  amendment of DR-0040 and DR-0041 waits with the second entry: the Change
  `decision-record-amendments` found that their placement rule also reaches the checkpoint stores of
  `di-effect-data`, which the check of 2026-11-28 did not name, so the Change that settles the second
  entry amends both records once, every row of theirs that `decision-record-amendments` lists
  included. The owner answered the second entry on 2026-12-01: `di-effect-adapters` holds the code
  that loads a backend's client or opens the connection, and a domain package keeps the semantics over
  a client it is given. It left this proposal as the Change `connector-client-placement` on
  2026-12-01, which moved the FTP, SFTP, HTTP, fsspec and SQLite client code of `di-effect-data` and
  amended both records.
- E, packaging (the manifests of the nine packages and their build): item 18. It left this proposal as
  the Change `version-floor-repairs` on 2026-11-30.

Order (decision 21): the Change `tooling-core-runtime-convergence` landed first, on 2026-11-28. Then the
five admitted Changes go in the order that the maintainer proposed and the owner admitted that day:
`governance-access-model-removal`, then the groups of this Change, then `dolphindb-adapter-repairs`,
`data-platform-companion-services`, and `decision-record-amendments` last. Within this Change the groups
go A, B, C, D, then E, which the maintainer added for item 18 and placed last because no group depends on
it. The design of each group names the files that it shares with another group before its work begins. A
record that has both a repair and an amendment is amended once, after the repair. A removal that this
Change dates "in 0.5.0" assumes that 0.5.0 is tagged after its group has landed, so that one breaking
release holds every removal; if the owner tags 0.5.0 earlier, the removal moves to the next breaking
release.

Out of scope: the wording of the records, which the Change `decision-record-amendments` holds; and the
rows that the Changes `data-platform-companion-services`, `governance-access-model-removal` and
`dolphindb-adapter-repairs` hold already.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None until a group leaves this proposal, so `skip_specs: true` applies. Intended: the requirements that
state the repaired behaviour, in the capabilities that own it. The design of each group names them per
unit and item; `pipeline-ir` "Mandatory Audit Envelope" is restated to the keys that the code emits
(U10), `data-platform` "Generic Multi-Source Fusion and Substrait Support" is restated once by group D,
without its sentence on IR-first execution on DuckDB (item 4) and with only the Substrait claims that the
code builds (item 24, decision 8), and the scenario of `layer-direction` "Governed Runtime Capabilities
Use Canonical Owners Directly" names `asyncio.to_thread` (item 10, decision 2).

## Impact

- Behaviour that a caller sees, from the study's column of that name: a hand-built Computation whose
  effect returns a raw value raises `ContractError`; `ConfigError.code` is no longer `None`; the Mermaid
  identifiers change; a pipeline without metadata gets the missing-key issues under `governance`; the
  emitted envelope keeps only the keys that the code writes, and stored hashes may change; the text for
  an unknown object changes, and a content hash over it; the synchronous path emits one more event. From
  the decisions of 2026-11-17: an exception of a hook handler that aborts `resolve` today is logged; the
  limit errors report codes of their own; `RetentionPolicy` raises a built-in exception; `fetch` stops
  being accepted as a value of `sql.mode`; `optional_with_hooks` leaves with its event; `Computation`
  loses three fields; `ResourceLimits` loses two fields with their two errors; `sql_step` and
  `dolphindb_step` leave; `AsyncInjector` takes a hook manager. From the judgment of 2026-11-28: the
  names that items 1 to 11 remove leave, with `deterministic_edges()` and the extras `resilience` and
  those of orjson, msgpack and msgspec; the import path of `Effect` moves; `attempt` and the other
  capture functions capture every `Exception` but the framework `Error`; a scope's teardown runs in
  reverse order of creation and raises several failures as one `ExceptionGroup`; the limit errors stop
  deriving from `ContractError`; a blank required metadata value counts as missing; the query IR's format
  label changes. The changelog of the release that carries a unit or an item names its change.
- Code: the core runtime (injector, resolvers, scope, hooks, exceptions, serde, graph, config, the
  optional hooks, the resilience helpers, the type parameters and the typed IR), the decorators of five
  packages, the pipeline IR and its audit envelope, the metadata and policy resolution of
  `di-effect-data`, the SQL execution modes and the DuckDB IR methods of `di-effect-adapters`, the
  orchestration export, the configuration and IO helpers of `di-effect-stdlib`, the manifests of the nine
  packages, the import-linter contract, the examples and guide pages that the items name, and the
  benchmarks.
- Open for the owner: any decision that the owner overturns, and an item whose design finds a consumer
  that the check of 2026-11-28 missed, which comes back to the owner before it changes.
- Not repeated before this Change: 129 of the 159 rows rest on the inventory's checks. Whoever takes up a
  unit runs its rows again first.
- Records: the study holds every row with its record line, its check, its class and the reason; its page
  of decisions holds what was decided, what was judged again and what each was checked against.

Owner: the repository owner. Next action: none in this proposal; every group and both entries of
U18 have left it, the second as the Change `connector-client-placement` on 2026-12-01.
