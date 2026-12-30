# Changelog

- **Status**: Active
- **Last Updated**: 2026-12-23

All notable changes to the di-effect monorepo will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/), and versions follow
[Semantic Versioning](https://semver.org/).

- **Reference map**: [Release Hub](docs/reference/release/README.md)

How to read this file:

- Package roots do not keep local release-history-like files (`CHANGELOG.md`, `HISTORY.md`,
  `NEWS.md`, `RELEASE_HISTORY.md`, and similar); every package README points here.
- Each release has the parts of Keep a Changelog: `Added`, `Changed`, `Deprecated`, `Removed`,
  `Fixed` and `Security`. Inside a part, a sub-heading groups the entries of one subject.
- Start with the `Package impact summary`, the first sub-heading of `Changed`, when you want
  package-scoped release context first.
- A sub-heading marked `Breaking` names what a user of the packages has to change.

---

## [Unreleased]

### Changed

- Lock ETHOS `0.3.0-beta.3` instead of `0.3.0-beta.2` and rebind the hook runtime to it. No
  specification requirement changes (`skip_specs`).
- Lock ETHOS `0.3.0-beta.2` instead of `0.3.0-beta.1` and rebind the hook runtime to it. No
  specification requirement changes (`skip_specs`).

#### Breaking: Python 3.14 is the floor

- Every package requires Python `>=3.14,<3.15`; 0.5.0 declared `>=3.12,<3.15`. Python 3.12 and 3.13
  are no longer supported, the toolchain installs 3.14 alone, and the test tree runs once,
  `tests-3.14`.

#### Breaking: default output paths move from `var/` to `build/`

- The products write their default output under `build/`, in the homes ETHOS's artifact layout
  names: the IR store under `build/artifacts/ir-cas`, the plugin cache under
  `build/runtime/tool-cache/di-effect/cli_plugins.json`, and the plugin snapshot under
  `build/evidence/system/cli_plugins.json`, written when the working directory has a
  `build/evidence/`. `di-effect resources audit` reads `build/runtime/work/resources/audit.jsonl`.
  0.5.0 used `var/` for all four. `DI_EFFECT_IR_CAS_ROOT`, `DI_EFFECT_EVIDENCE_DIR`,
  `DI_EFFECT_CLI_PLUGINS_CACHE_PATH` and the audit path argument still choose another place.
- `di-effect init` scaffolds a plugin under `plugins/<name>`; 0.5.0 used `var/plugins/<name>`.
  `--plugin-dir` still chooses another place.

#### Repository

- The repository is governed by ETHOS 0.3.0-beta.1, which upgrades from 0.2.0, and its uv pin
  moves to 0.14.0.
- The repository publishes to GitHub alone, with its whole history, and becomes public there by the
  owner's decision. GitHub's hosted runners verify pushes to `dev`, `main` and proposal branches,
  and pull requests. The GitLab pipeline and its generated file are removed (DR-0054).
- The repository is governed by ETHOS 0.2.0, which upgrades from 0.2.0-beta.18.
- The repository is governed by ETHOS 0.2.0-beta.18, which upgrades from 0.2.0-beta.16. `modules`
  under `[screen]` in `.ethos/profile.toml` declares the modules that may write standard output
  and standard error, and the projected CI workflow is regenerated from beta.18's template.
- DR-0052 is kept as a superseded record with DR-0054 as its successor, a status beta.16 reads.

### Fixed

- On Python 3.14, registering a callable with a parameter annotated by a name imported only for type
  checking no longer raises `NameError`; the parameter is left unmarked. 0.5.0 raised it.
- A scope whose cleanup is interrupted by a `KeyboardInterrupt` or another exception that is not an
  ordinary error no longer loses the failures its other teardowns raised: the interrupt leaves as
  itself, with them in its context, and the exception the caller was handling keeps its own.
- A registry change or a release of an injector scope that retires several singleton caches no
  longer reports one of their teardowns' failures and drops the rest: every retired cache is cleaned
  up, and their failures reach the caller the way one scope's do. 0.5.0 dropped them and raised them
  again at a later close.
- A read gateway refuses a rule whose conditions carry a key it cannot evaluate (`environment`,
  `region`, `classification`, `licence`) instead of ignoring the key and admitting the read.
- Two teams whose names yield the same native slug are refused by the native-owner projections
  instead of sharing one DolphinDB group or Kubernetes namespace.
- The DolphinDB OAuth bridge refuses redirects, so credentials are not forwarded to another
  host, and refuses a malformed or oversized request body.
- Resource URIs and `resources init-pack --type` refuse path traversal out of the packs root.
- A failed dependency registration leaves the injector registry unchanged; the plan cache key
  includes the computation's effect; the global cache is keyed by injector identity; async
  request-scope instances are shared by the whole task tree; `NameKey` equality ignores
  `display`; `safe_encode` reports only ancestor cycles; `di.plan.run` error events cover every
  exception; async scope waiters are released on any `BaseException`.
- The CDC fusion converts minute tokens past 24 hours; the DuckDB sink infers column types across
  every row and refuses mismatched key sets; overwrite runs in one transaction; the single-file
  checkpoint store serialises concurrent writers; Kafka events carry a sequence from partition and
  offset and keep milliseconds; CSV type inference keeps leading zeros; `require_positive_int`
  refuses non-integers; raw landing checks order-key uniqueness; multi-output steps store every
  output; a dataset with no producer takes its consuming pipeline's metadata.
- SQLAlchemy `fetch_sql` uses the transaction connection; the Postgres event store rolls back on
  failure; the gateway edge refreshes keys outside the state lock; FTP validates its path before
  connecting; a failed DolphinDB session is discarded from the pool; a failed upload removes
  the uploaded variables.
- An explicit empty environment mapping no longer falls back to the host environment; an empty
  environment variable keeps the config default; a dotenv key without a value is skipped; file
  writes are atomic; `doctor` `-` output is raw and the plugins cache works under `--json`;
  date-only strings cast to midnight on both parser paths; `StreamContext` refuses booleans.

### Security

- The Redis cache stores JSON values instead of pickles and clears only keys under its own
  prefix; the HTTP governance surfaces refuse redirects and bound request bodies.

---

## [0.5.0] - 2026-12-01

### Added

- `di-effect-core` gains two extension points: `di_effect_core.events.bus` with the `EventBus`
  protocol, `NoopEventBus` and `HookEventBus`, and `di_effect_core.runtime.clock` with the `Clock`
  protocol, `SystemClock` and `FrozenClock`. Import each from its module (`protocol`, `noop`,
  `hooks`, `system`, `frozen`).
- `di-effect-stdlib` gains `iter_jsonl_documents`, `tail_jsonl_lines` and `tail_jsonl_mappings` in
  `di_effect_stdlib.config.loaders.formats.jsonl.load`; the tail readers are bounded by lines and,
  with `max_bytes`, by bytes. `di_effect_stdlib.text` gains `replace_marked_lines`.
- `di-effect-data` gains `di_effect_data.platform`, the target architecture of the quant data
  platform as structured data.
- A provider of `di-effect-core` declares its teardown by its form: a generator function, or a
  function decorated with `contextlib.contextmanager`, yields the instance, and the scope that owns
  the instance exits it when the scope ends: a request scope at its exit, a session scope when it
  ends or is cleared, singletons at `shutdown`. Teardowns run in reverse order of creation, every
  one of them, and a scope raises one failure as itself and several as one `ExceptionGroup`.
- `di-effect-core` gains `ResourceLimitError` (`di_effect_core.exceptions.runtime.limit`), the
  public category of the three limit errors; `captured` (`di_effect_core.result.safe`), the one
  capture rule of the safe API; `di_effect_core.events.names`, which declares the name of each event
  that the core emits; and a read-only `hooks` property on `Injector` and `AsyncInjector`, with
  `AsyncInjector(hooks=...)` taking a hook manager as `Injector` does.
- `di-effect-data` gains `normalize_metadata` (`di_effect_data.metadata.normalize`), which
  normalizes metadata values where they enter; `cas_hash` (`di_effect_data.ir.storage.cas`), the
  hash under which the IR store keeps a payload; `QUERY_IR_FORMAT`
  (`di_effect_data.ir.storage.constants`), the query IR's format label; and
  `MetadataRegistry.strict` with `resolve_strict`, the registry's declared default for strictness.
  `di-effect-adapters` gains `SQL_MODE_EXTRACT` (`di_effect_adapters.database.sql.execution.modes`)
  in place of `SQL_MODE_FETCH`.
- `di-effect-adapters` gains the broker client factories that `di-effect-orchestration` held:
  `create_kafka_consumer` and `create_kafka_producer` in `di_effect_adapters.messaging.kafka`, and
  `create_rabbitmq_connection` in the new `di_effect_adapters.messaging.rabbitmq`, with the extra
  `rabbitmq`.
- `di-effect-adapters` gains the clients that the connectors of `di-effect-data` opened, and its
  fsspec helpers: `read_ftp_object` and `write_ftp_object` in `di_effect_adapters.storage.ftp`,
  `read_sftp_object` and `write_sftp_object` in `di_effect_adapters.storage.sftp`,
  `create_sqlite_connection` in `di_effect_adapters.database.backends.sqlite`, `send_http_request`,
  `HttpStatusError` and `http_network_errors` in the new `di_effect_adapters.network.http`, and
  `filesystem_for`, `open_file` and `open_files` in `di_effect_adapters.storage.filesystem`, with
  the extras `sftp`, `httpx` and `fsspec`.

### Changed

#### Package impact summary

This release removes six of the fifteen distributions and 340 of the 359 `di-effect` commands,
raises the Python floor from 3.6 to 3.12 and drops Windows. The sub-headings marked `Breaking` list
every removal with what to use instead.

- [`di-effect-core`](packages/di-effect-core/README.md): takes over three modules and the
  `immutables` extra of the removed `di-effect-compat`; loses the `docs`, `orjson` and `resilience`
  extras, the resilience patterns and the module paths listed under `Removed`; the registry
  publishes immutable versions that scopes hold; an event bus protocol and a clock protocol are
  added; hook failures are logged in place of raised, safe capture takes every exception but the
  framework's own, and the limit errors have codes of their own; the typed pipeline IR of
  `di_effect_core.ir` leaves; `expand_env_var`, which moves to `di_effect_stdlib.config.environ`, no
  longer counts `%` as an expansion token, so at depth zero it returns a string such as `50%`
  instead of raising.
- [`di-effect-stdlib`](packages/di-effect-stdlib/README.md): model validation needs Pydantic 2;
  eleven functions, `safe_resolve` of `di_effect_stdlib.io.paths` and the Windows path module leave;
  bounded JSONL readers are added; a backslash in a glob pattern of the path-scan functions or in a
  resource path is taken literally, no longer rewritten to a slash; the `msgpack`, `msgspec` and
  `orjson` extras leave with the serialization helpers; TOML is read with `tomllib` and `.env` files
  with python-dotenv alone; a populated `BaseConfig` refuses assignment.
- [`di-effect-adapters`](packages/di-effect-adapters/README.md): owns the event envelope that
  `di-effect-contracts` held, as `di_effect_adapters.messaging.events`; `transaction_scope` rolls
  back on every exception; the read mode of `sql.mode` is `extract`, and `fetch` is refused;
  `DuckDBEngineAdapter` leaves; the Kafka and RabbitMQ client factories move in, with the extra
  `rabbitmq`; the FTP, SFTP, SQLite and HTTP clients of the data connectors and the fsspec helpers
  move in, with the extras `sftp`, `httpx` and `fsspec`.
- [`di-effect-data`](packages/di-effect-data/README.md): the `soda` extra and integration leave with
  four CSV option resolvers; the KS drift check is corrected; the policy registry declares the
  default for strictness and loses six keys, and its version becomes 3.0.0; a profile checks empty
  metadata; the IR audit envelope holds only the keys that emission writes; the typed IR runner,
  `sql_step`, `dolphindb_step` and `deterministic_edges()` leave; the Kafka source builds its
  consumer through `di-effect-adapters`, and the `kafka` extra installs `di-effect-adapters[kafka]`;
  the FTP, SFTP, HTTP and SQLite connectors open their clients through `di-effect-adapters`, the
  `api` and `sftp` extras install `di-effect-adapters[httpx]` and `di-effect-adapters[sftp]`, and
  the `fsspec` extra leaves with the filesystem helpers.
- [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): depends on
  `di-effect-adapters` and Cyclopts and provides `di-effect orchestration task invoke` as a CLI
  plugin; the `temporal` extra and `di_effect_orchestration.workers` leave; `run_saga` compensates
  for every exception; the orchestration compile reads the registry's default for strictness, so it
  returns its warnings in the plan unless a caller asks for `strict=True`, and raises for an error
  whatever `strict` says; an event export takes its run key from `event.id` alone; the Kafka and
  RabbitMQ client factories move to `di-effect-adapters`, and the `kafka` and `rabbitmq` extras
  leave.
- [`di-effect-governance`](packages/di-effect-governance/README.md): `di_effect_governance.kernel`
  and `di_effect_governance.runtime.temporal` leave, and so does the access model with the data-map
  view; `all` no longer installs `openmetadata`; the OpenLineage emitter works with the real client.
- [`di-effect-cli`](packages/di-effect-cli/README.md): rebuilt on Cyclopts with `init`, `doctor`,
  `resources` and plugins; it no longer depends on `di-effect-tooling`, Typer or Click, and it holds
  the resource-pack implementation.
- [`di-effect-observability`](packages/di-effect-observability/README.md) and
  [`di-effect-test`](packages/di-effect-test/README.md): no module and no public name leaves; the
  Python range and the dependency floors change.

#### Breaking: Python and Pydantic

- Every package requires Python `>=3.12,<3.15`; 0.4.0 declared `>=3.6,<3.14`. Python 3.6 to 3.11 are
  no longer supported, and Python 3.14 is.
- `di-effect-stdlib[pydantic]` requires `pydantic>=2.13.4`; Pydantic 1 is no longer supported.
  Validation goes through `model_validate`, and a model class that offers only `parse_obj` is
  refused. `load_pydantic2_model` and `load_pydantic_any_model` of
  `di_effect_stdlib.config.loaders.core` are removed: use `load_pydantic_model`.
  `validate_pydantic2`, `validate_pydantic_any` and `report_from_pydantic2_error` of
  `di_effect_stdlib.interop.validation` are removed: use `validate_pydantic` and
  `report_from_pydantic_error`.

#### Breaking: the `di-effect` command

- The command is built on Cyclopts. Typer and Click are no longer dependencies of `di-effect-cli`,
  and help text follows Cyclopts. Of the 359 commands that 0.4.0 registered, 19 remain: `init`,
  `doctor graph`, `doctor plan`, `doctor plugins`, the fourteen `resources` commands, and
  `orchestration task invoke`, which `di-effect-orchestration` now registers as a plugin.
- The global options `--config` and `--config-section` are removed with the per-command
  configuration layer; `--log-json` stays. `doctor config` and `doctor format` are removed.
- `init` creates a plugin scaffold only and requires `--plugin-name`. Its options `--surface`,
  `--config`, `--config-section`, `--key`, `--template-format`, `--command`, `--env-prefix`,
  `--completions`, `--completions-output` and `--shell` are removed. For shell completion run
  `di-effect --install-completion`.
- The `resources` commands take `--project-root` for the directory that holds `resources/`, and read
  the resource rules from `resources/rules.toml`.
- A CLI plugin, registered in the entry-point group `di_effect_cli.plugins`, must provide a Cyclopts
  `App`; a Typer application is no longer loaded. `di-effect init --plugin-name <name>` writes a
  scaffold of one.
- Nine command groups are removed with every sub-group and command below them: 338 commands in 88
  groups. They operated this repository, not the packages, and `di-effect` has no successor for
  them.
  - `ci` (5 commands) with `ci templates`: ran and synchronized the repository's pipelines. ETHOS
    generates them from `.config/ci/verification.toml`.
  - `control-plane` (29 commands) with `control-plane check` and `control-plane task`: agent
    coordination of this repository. No successor.
  - `docs` (44 commands) with `docs artifacts`, `docs check`, `docs format`, `docs inventory`,
    `docs mermaid`, `docs normalize`, `docs normalize markdown`, `docs normalize mermaid`,
    `docs release` and `docs sync`: checks, normalization and generation for the repository's
    documents. No successor; the documents are read as Markdown.
  - `env` (4 commands: `apply`, `doctor`, `install`, `python`): run `mise install --locked` and
    `mise run bootstrap`.
  - `policy` (1 command, `policy run`): the repository's checks run with `mise run check`.
  - `repo` (218 commands) with `repo architecture`, `repo autonomy`, `repo autonomy acceptance`,
    `repo autonomy container`, `repo branch`, `repo changed-scope`, `repo check`,
    `repo check artifacts`, `repo check boundaries`, `repo check cli`, `repo check config`,
    `repo check dependencies`, `repo check governance`, `repo check imports`, `repo check layout`,
    `repo check mcp`, `repo check paths`, `repo check policy`, `repo check portability`,
    `repo check quality`, `repo check resources`, `repo check runtime`,
    `repo check runtime temporal`, `repo check runtime work-tracking`, `repo check worktree`,
    `repo cleanup`, `repo governance`, `repo governance report`, `repo integration`,
    `repo normalize`, `repo ontology`, `repo openspec`, `repo openspec check`,
    `repo openspec taxonomy`, `repo opportunity`, `repo package`, `repo package layout`,
    `repo package metadata`, `repo pre-commit`, `repo quality-inventory`, `repo requirements`,
    `repo scaffold`, `repo task-branch`, `repo task-worktree`, `repo temporal`, `repo tool-stack`,
    `repo workflow`, `repo workflow data-platform` and `repo workspace`: checks and workflows of the
    repository. `mise run check` and the sessions of `noxfile.py` run the checks that remain. In
    place of `repo workflow examples`, run an example as a module, for example
    `python -m examples.core.dependency_injection.injector_basics`.
  - `test` (8 commands) with `test benchmark`: run pytest, or the `tests` session of `noxfile.py`
    for Python 3.12, 3.13 and 3.14.
  - `tools` (17 commands) with `tools airflow`, `tools bi`, `tools bi superset`, `tools dagster`,
    `tools dbt`, `tools dolphindb`, `tools dolphinscheduler`, `tools dolphinscheduler quant-daily`,
    `tools integration`, `tools integration mysql`, `tools lineage`, `tools prefect` and
    `tools prefect quant-daily`: launchers of the service stacks. Start the integration stack with
    `docker compose` as [tools/README.md](tools/README.md) describes; `nox -s services` starts the
    others. The quant daily Prefect flow and the DolphinScheduler export and registration are
    example modules under `examples/data_platform/stacks/`.
  - `workspace` (12 commands) with `workspace ide`, `workspace mcp` and `workspace mcp server`: IDE
    settings and MCP client configuration of this repository. No successor.

#### Breaking: resource identifiers of the example pack

- The 19 resources under `resources/packs/examples/` are renamed to kebab-case: an underscore in a
  file name, and in the directory `quant_scenarios`, became a hyphen, and so did the same segment of
  each resource identifier and the registry tag `quant_scenarios`.
  `res://di-effect/examples/ddb/examples/orders/load_orders@v1`, for example, is now
  `res://di-effect/examples/ddb/examples/orders/load-orders@v1`. The content of the resources and
  their digests did not change. An identifier with an underscore is no longer registered: write the
  hyphen where you name one. The table, function and step names inside the resources and the
  examples keep their underscores.

#### Breaking: backslashes in paths

- The glob patterns of `di_effect_stdlib.io.path_scan` and the relative paths that
  `di_effect_stdlib.resources.resolver` resolves no longer rewrite a backslash to a slash: on macOS
  and Linux a backslash is taken literally. Where you wrote a backslash as a separator, write a
  slash.

#### Breaking: resolution, scopes and argument checks

All in `di-effect-core` unless named.

- `Injector.run` and `AsyncInjector.run` raise `ContractError` when a computation's effect returns a
  value that is not a `Result`; both are typed by the computation they take and return
  `Result[E, T]`.
- The dependencies of a computation and the parameters of a provider are resolved in name order on
  every path, synchronous and asynchronous.
- `AsyncInjector` calls a synchronous provider or constructor in a worker thread
  (`asyncio.to_thread`); a provider that must run on the event loop is written as a coroutine
  function. When one resolution of `resolve_all` fails, the others are cancelled and the failure is
  raised as its own type. A caller that waits for an instance whose creation was cancelled creates
  it itself, where 0.4.0 cancelled it too.
- Both injectors emit `di.resolve.start` and `di.resolve.error` for an unregistered key, and
  `di.resolve.error` for any exception of a resolve; the synchronous injector emits it for each key
  that a cycle started. A scope builds its events only when its hook manager has listeners.
- A scope closes only what a provider declared as its teardown (see `Added`). An instance that has
  `close()` or `__exit__` is no longer closed by the scope that holds it; write its provider as a
  generator function. A teardown failure is raised as itself, or several as one `ExceptionGroup`, in
  place of `ContractError`, after the registration, release or shutdown that ran it has completed; a
  failed shutdown is not retried, because a teardown that has run cannot run again. `__post_init__`
  runs on the value that a teardown provider yields. Registering a provider with a teardown for the
  transient scope raises `ValueError`, and an asynchronous generator provider `TypeError`.
- `RetentionPolicy` raises `TypeError` for a bound of the wrong type and `ValueError` for one out of
  range, in place of `ContractError`. In `di-effect-stdlib`, `load_pydantic_model` raises
  `TypeError` for a model without `model_validate`, `load_config_file` for loaders that are not a
  mapping, `merge_mappings` for a layer that is not a mapping, and `load_config` raises `ValueError`
  for files without loaders, each in place of `ConfigError`; a path without an extension and an
  extension without a loader still raise `ConfigError`.

#### Breaking: errors, hooks and runtime helpers

All in `di-effect-core` unless named.

- The three limit errors derive from `ResourceLimitError`, directly under `Error`, in place of
  `ContractError`, and report `DI-LIMIT-001` (`ResolutionDepthExceededError`), `DI-LIMIT-002`
  (`GraphSizeExceededError`) and `DI-LIMIT-003` (`CacheSizeExceededError`) in place of
  `DI-CONTRACT-001`; a handler of `ContractError` no longer catches them. Their context keeps eight
  keys, like every error. `ConfigError` reports `DI-CONFIG-001`. `with_context` and `with_code` copy
  any framework error; they raised `TypeError` for every class whose constructor takes other
  arguments.
- `attempt`, `safe`, `map_safe`, `flat_map_safe` and `IO.from_callable` capture every `Exception`
  but the framework's `Error` as a failure; each takes `exceptions=` to narrow the rule, which
  `captured` states. `exceptions=()` now captures nothing, where it meant the default set, and
  `attempt` no longer passes an `exceptions=` keyword argument to the function that it calls. In
  `di-effect-orchestration`, `run_saga` compensates the completed steps for every exception and
  raises again one that capture does not take, such as a `ContractError` or a cancellation;
  `SimpleObservable.subscribe` hands `on_error` what capture takes. In `di-effect-adapters`,
  `transaction_scope` and `async_transaction_scope` roll back on every exception.
- The hook manager contains every `Exception` that a handler, the sampler, or a plugin's `setup` or
  `teardown` raises, and logs it once at warning level with its traceback; a resolve or a run is no
  longer stopped by a plugin. What is a `BaseException` and not an `Exception`, such as a
  cancellation, passes. An `on_resolve` callback of `optional` follows the same rule, and
  `HookEventBus.publish` returns its event. A `manifest()` that raises any exception is refused with
  `ContractError` at registration.
- The protocols `InjectorContext` and `AsyncInjectorContext` declare a read-only `hooks` property in
  place of `_hooks`, and the injectors lose the `_hooks` property and its setter; an implementation
  of either protocol renames the attribute.
- `safe_encode` and `SafeJSONEncoder.default` never raise, and their fallback text holds no memory
  address: an object with the default `repr` encodes as `<module.Class object>`, a built-in `repr`
  loses its ` at 0x...` (`<function f>`), one whose `repr` raises encodes as
  `<Unrepresentable Class>`, and a cycle as `<CycleDetected: list>`.
- `DependencyGraph.to_mermaid` numbers its nodes in key order (`n0`, `n1`, ...), so two keys never
  share an identifier; `GraphStatistics.scope_distribution` is a frozen mapping, and `to_dict`
  returns a copy; `add_edge` raises `TypeError` for a key that is not a `TypeKey` or `NameKey`.
- `ResourceLimits` loses `resolution_timeout_ms` and `factory_timeout_ms`, which bounded nothing,
  and `DIConfig.to_dict` the two keys; wrap an asynchronous call in `asyncio.timeout`.
- In `di-effect-stdlib`, a populated `BaseConfig` refuses assignment and deletion with
  `AttributeError`. JSON configuration files are read with `json` and TOML files with `tomllib`, so
  a TOML document that begins with a byte order mark raises `TOMLDecodeError` in place of
  `UnicodeDecodeError`; `.env` files need python-dotenv, the `config` extra.
- The public decorators that keep a signature, `safe` and `cached` among them, are typed with a
  parameter specification: a type checker sees the decorated function's parameters. `validated`
  applied to an async function is typed as returning an awaitable of its `Result`.
- A `DependencyError` for a missing httpx carries the feature `httpx` in place of `api`, and one for
  a missing fsspec the feature `di_effect_adapters.storage.filesystem`; the messages are unchanged.

#### Breaking: pipeline metadata, IR and export

All in `di-effect-data` unless named.

- The policy registry declares `strict = false`, the one default for strictness. Every validating
  surface takes `strict: bool | None = None` and reads the registry's value for `None`; a caller's
  `strict=` overrides it, and `MetadataRegistry.resolve_strict` states the rule. `strict` decides
  whether a warning is an error; an error raises whatever it says. In `di-effect-orchestration`,
  `compile_orchestration_plan` and `compile_orchestration_source`, which defaulted to `strict=True`,
  therefore return their warnings in the plan by default and raise for a warning only with
  `strict=True` or under a registry that declares `strict = true`; they raise for an error with
  `strict=False` too, as `compile_pipeline` does. `resolve_step_metadata` and
  `validate_policy_semantics` take `strict` as a keyword without a default; `MetadataRegistry` takes
  `strict` as a keyword without a default, and `MetadataRegistry.allow_all_registry` takes it too. A
  registry file that omits `strict` is lenient.
- The registry parser refuses a field that the registry format does not define, at the top level, in
  a profile and in a key; a registry file with such a field no longer loads.
- `validate_metadata` checks an empty mapping like any other, so a pipeline without metadata gets
  the missing-key issues of its profile; under `governance` those are `audit.sink` and
  `ownership.team`.
- Metadata values are normalized once, where they enter a `StepSpec`, a `PipelineSpec`,
  `validate_metadata` or the defaults of `merge_metadata`: a string value is stripped, and a key
  whose string value is blank is dropped. A blank value is therefore absent: a blank required value
  counts as missing, a blank step value no longer shadows the pipeline's value or a default, and a
  blank typed or enum value, such as `sql.mode = ""`, gets no type error.
- The IR audit envelope holds `pipeline.ir.hash`, `policy.profile` and `policy.registry.version`,
  and `query.ir.logical.hash`, `release.version` and `run_id` when present; no caller adds or
  replaces a key. `build_ir_envelope` loses `query_physical_hash`, `engine_target`, `engine_version`
  and `extra`, and `emit_pipeline_ir` loses `extra`. The data map takes both IR hashes of a lineage
  edge from the payloads that emission stores, through `cas_hash` of
  `di_effect_data.ir.storage.cas`, not from metadata: every edge carries `pipeline_ir_hash`, and the
  edges of a spec with SQL steps carry the spec's `query_ir_logical_hash`.
- The query IR's format label is `sql.steps`, which names what it carries, in place of
  `substrait.logical.placeholder`; every stored query IR hash changes with it.
- `PipelineSpec.edges` holds the edges sorted and without repeats, so two specs of one graph are
  equal.
- A lower-bound issue for `backfill.max_runs` or `sla.max_duration_s` is reported only when the
  value is lowered.
- In `di-effect-adapters`, the read mode of `sql.mode` is `extract`, the registry's name, and the
  default; `resolve_sql_mode` and `run_sql_step` refuse `fetch` with the one message
  `sql.mode must be execute or extract`.
- In `di-effect-orchestration`, an event trigger's run key is `event.id`, with `event.partition`
  when present; without `event.id` there is no run key, and the run id comes from the adapter
  context, then `run.id`, never from the event name. The Dagster sensor passes the run key as it is.

#### Breaking: the DolphinDB script runner

- `run_dolphindb_script`, `run_dolphindb_inline` and the `run_script` and `run_inline` of
  `DolphinDbSession` return what the session returns. A script without a result returns `None`,
  which is a successful run; it used to raise `RuntimeError("DolphinDB did not return a result")`.
  The DolphinDB source of `di-effect-data` refuses a script that returns `None`.
- A script receives a parameter mapping that is not empty as the session variable `params`, a
  dictionary, and the sink's rows as `data`, a table when they are row mappings; both are removed
  after the run. A script reads them at its top level, as `params["ddb.target.table"]`. An empty
  list of rows is refused, and the sink with a client runs no script when it has no rows.
  `run_dolphindb_script`, `run_dolphindb_inline`, `DolphinDbClient.run_script` and the reuse client
  take the rows as the keyword-only `data`.
- `DdbSessionOptions.protocol` takes one of the client's constants, `PROTOCOL_DEFAULT`,
  `PROTOCOL_DDB`, `PROTOCOL_PICKLE` or `PROTOCOL_ARROW`, which
  `di_effect_adapters.database.dolphindb.config.connection.session` exports; a name is refused.
  Compression needs `PROTOCOL_DEFAULT` or `PROTOCOL_DDB`. The session factory no longer renames
  `enableASYNC` to `enableASYN`.
- The `dolphindb` extra of `di-effect-adapters` requires `pandas>=3.0.3`, which the runner uses to
  upload row mappings as a table.

#### Breaking: catalog and lineage

- `di_effect_governance.catalog.openmetadata` registers tables over OpenMetadata's REST interface:
  `openmetadata_client(host, token)`, `build_openmetadata_table_request(entry, schema_fqn=...)` and
  `register_openmetadata_table(client, entry, schema_fqn=...)` replace
  `build_openmetadata_table_payload` and `emit_openmetadata_table`. The request is the server's
  create-table request; the columns come from the entry's typed `schema["fields"]`, the tier from
  `metadata["tier"]` and the domain from `metadata["domain"]`, and an entry without typed fields, an
  unknown type, tier or owner is refused. `openmetadata_table_fqn` stays.
- `openlineage_dataset(namespace, name, *, fields=None, column_lineage=None, facets=None)` requires
  the namespace and no longer takes an asset; `openlineage_namespace(scheme, authority)` builds one.
  `openlineage_run_event` takes datasets built that way and drops `dataset_namespace`; it adds the
  `jobType` facet and, with `parent_run_id`, `parent_job_namespace` and `parent_job_name`, the
  `parent` facet. The producer is the package's PyPI URL with its version instead of `di-effect`.
  The event time ends in `Z` instead of `+00:00`, which OpenMetadata's OpenLineage endpoint refuses;
  a job type outside `PIPELINE` and `STEP`, a processing type outside `BATCH` and `STREAMING`, and a
  schema field without a name are refused.
- The policy registry of `di-effect-data` gains the pipeline key `catalog.domain`.

#### Platforms, dependencies and the repository

- **Platforms.** This release supports macOS on arm64 and Linux on arm64 and x86-64, and drops
  Windows, on which 0.4.0 ran its fast tests. `uv.lock` and the toolchain lock cover these three
  platforms alone. The proof of this release ran on macOS (arm64).
- **Dependency floors.** Each requirement has one floor in place of one floor per Python version.
  Required dependencies: every package except `di-effect-test` requires `attrs>=26.1.0`, and none
  requires `typing-extensions`; `di-effect-core` requires `cachetools>=7.1.4` (was `>=4.2.0`),
  `lazy-object-proxy>=1.12.0`, `packaging>=26.2`, `pluggy>=1.6.0` and `pyrsistent>=0.20.0,<1.0`;
  `di-effect-cli` requires `cyclopts>=5.5.0` and `jsonschema>=4.26.0`; `di-effect-orchestration`
  requires `cyclopts>=5.5.0` and `di-effect-adapters`; `di-effect-stdlib` requires
  `packaging>=26.2`; `di-effect-test` requires `pytest>=9.0.3` (was `>=6.0`). Extras whose floor
  crosses a major version on Python 3.12: `pydantic>=2.13.4` (was `<2`),
  `dask[distributed]>=2026.8.0` (was `==2023.7.1`), `filelock>=4.2.9`, `redis>=8.0.0`,
  `paramiko>=5.0.0` and `structlog>=26.1.0`. Each package's `pyproject.toml` states the rest.
- **Registry versions.** The `di-effect-core` registry publishes each change as an immutable version
  of registrations and aliases and keeps two versions by default, the current and the previous one
  (`RetentionPolicy.max_generations`). A scope resolves through the version it bound until it is
  reset or released, in the sync, the thread-safe and the async injector alike.
  `di_effect_core.registry.versions` holds `RegistryVersion` and `RetentionPolicy`.
- Every package, and the root, reads its version from the root `VERSION` file through hatchling's
  version source; no manifest repeats it. The build floors each requirement on another di-effect
  package at that version: every manifest names the hatchling hook
  `packages/di-effect-core/hatch_build.py` and writes those requirements without a version, and the
  published requirements keep the form `>=` the version. The plugin scaffold of `di-effect-cli`
  requires `di-effect-core` at the installed version of `di-effect-core`, and the optional-package
  catalog of `di-effect-core` gives `di-effect-stdlib` that version; the probe of the `stdlib` extra
  of `di-effect-observability` requires `di-effect-stdlib` at the version of
  `di-effect-observability`, as the extra does. The repository root is a uv workspace over every
  package under `packages/` with one `uv.lock` for Python 3.12 to 3.14. Build the packages from the
  source tree (`uv build --all-packages --sdist --wheel`): a wheel built from an unpacked source
  distribution cannot reach the `LICENSE` and `NOTICE` files that the manifests include from the
  root, so that build fails.
- The service stacks under `tools/integration`, `tools/openmetadata` and `tools/observability` are
  plain Compose files with loopback ports; each starts with one `docker compose` command and no
  repository code. The integration stack keeps its data in named volumes and reads
  `tools/integration/integration.env`, which the quant daily example falls back to; the OpenMetadata
  and Collector stacks keep no data and read their variables from the environment that the service
  tests set. The Nox session `services` starts the stacks that its tests need on free ports and runs
  `tests/services`: a round trip through each connector factory (PostgreSQL, MySQL, Redis, RabbitMQ,
  Kafka on Redpanda), the quant daily example end to end on MySQL, and spans and metrics exported to
  the OpenTelemetry Collector; `-- tests/services/openmetadata` runs the catalog and lineage code
  against OpenMetadata, and `-- tests/services/heavy` adds DolphinDB and the example's DolphinDB
  variant.
- The Compose files name each image by tag and digest: PostgreSQL 19.0, MySQL 26.10.0.1, Redis
  8.12.0, RabbitMQ 4.4.1, Redpanda v26.3.1, DolphinDB v3.00.6, OpenMetadata 2.1.1 with Elasticsearch
  9.5.7, and the OpenTelemetry Collector 0.166.0; 0.4.0 used PostgreSQL 17.9, MySQL 8.4.8, Redis
  8.6.1, RabbitMQ 4.2.5, Redpanda v25.3.11 and DolphinDB v3.00.4. DolphinDB stays on v3.00.6, the
  newest server published for arm64; v3.00.6.4 is published for amd64 alone. Every service of the
  integration stack keeps its data in a named volume, and data that 0.4.0 kept under
  `var/tools/integration/` is not read. The PostgreSQL volume is mounted at `/var/lib/postgresql`,
  as the images of PostgreSQL 18 and later expect.
- The pipeline parameters (`.config/ci/verification.toml`) name the release branch `main`; it was
  `master`.
- The three compilation benchmarks run a computation: without a plan, with a cached plan, and with a
  plan that another injector cached in a shared plan cache; they used to resolve a class, which uses
  no plan. The concurrent singleton benchmark drives `ThreadSafeInjector` and no longer asserts the
  number of instances.
- The decision records say what the product does after the repairs of this release: the rules that
  the code had left behind are amended or withdrawn in each record, and the accepted requirements no
  longer ask for a Substrait plan, which nothing builds.

### Removed

#### Breaking: distributions

Six distributions are removed. No compatibility package and no forwarding module replaces them.

- `di-effect-tooling` (package `di_effect_tooling`): the tooling of this repository behind the
  `di-effect` command registry (policy checks, documentation and pipeline helpers, work tracking;
  1,984 modules). Its resource-pack code moved to `di-effect-cli`: `di_effect_tooling.repo.resource`
  is `di_effect_cli.resources`. The rest has no successor in the packages.
- `di-effect-contracts` (package `di_effect_contracts`): `di_effect_contracts.events` moved to
  `di_effect_adapters.messaging.events`; import `Event` and `new_event` from there.
  `di_effect_contracts.repo`, the records of the repository's own task and transition machinery, has
  no successor.
- `di-effect-compat` (package `di_effect_compat`): the backports for Python 3.6 to 3.11. Use the
  standard library of Python 3.12 (`importlib.metadata`, `importlib.resources`, `tomllib`,
  `functools`, `contextlib`, `datetime`, `graphlib`, `pathlib`, `shlex`, `zoneinfo`,
  `typing.dataclass_transform`, `str.removeprefix`) and `attrs` directly. Three modules moved to
  `di-effect-core`: `di_effect_compat.runtime.boundaries.sdk` is
  `di_effect_core.runtime.sdk.boundary` (without `construct_or_return`),
  `di_effect_compat.runtime.map_backend` is `di_effect_core.runtime.maps.backend` (without
  `set_map_backend_mode` and `reset_map_backend_selection`), and `di_effect_compat.typing.dynamic`
  is `di_effect_core.typing.dynamic`. Its extras were `immutables` and `all`; `immutables` is now
  `di-effect-core[immutables]`.
- `di-effect-ai` (package `di_effect_ai`): prompt templates and provider helpers for OpenAI,
  LangChain, LlamaIndex and MCP, with the extras `langchain`, `llama-index`, `mcp`, `openai` and
  `all`. No successor; call the provider's SDK.
- `di-effect-security` (package `di_effect_security`): `di_effect_security.security`, with the
  extras `bcrypt`, `cryptography`, `pyjwt` and `all`. No successor.
- `di-effect-surface` (package `di_effect_surface`): the invocation context and the gRPC, MCP and
  web transport helpers, with the extras `grpc`, `mcp` and `all`. No successor.

Nothing in the repository imported `di-effect-ai`, `di-effect-security` or `di-effect-surface`
except their own tests. A package returns when a consumer needs it.

#### Breaking: extras

- Removed the `resilience` extra of `di-effect-core` with `tenacity`, the `orjson` extras of
  `di-effect-core` and `di-effect-stdlib`, and the `msgpack` and `msgspec` extras of
  `di-effect-stdlib`, with the helpers that used them (see below).
- Removed the `docs` extra of `di-effect-core` (`sphinx`, `myst-parser`, `sphinx-rtd-theme`) and the
  module `di_effect_core.optional.docs`; `di-effect-core[all]` no longer installs Sphinx. The extra
  existed only for the hosted documentation build, which is removed with its Sphinx project. A
  project that installed `di-effect-core[docs]` to build its own pages declares those three packages
  itself.
- Removed the `soda` extra of `di-effect-data`, the `soda` data-quality integration and
  `di_effect_data.quality.engines.run_soda_checks`. `soda-core-pandas-dask` 3.5.6, the last release
  of that distribution, requires `distributed` 2023.7.1, which carries CVE-2026-23528
  (PYSEC-2026-169, fixed in `distributed` 2026.1.0) and cannot be installed with the Dask this
  package supports. Asking the quality integration registry for `soda` raises a `KeyError` that
  states the removal and its reason; the built-in checks and the `great_expectations` integration
  stay, and `di-effect-data[all]` lists every extra of the package.
- Removed the `temporal` extra of `di-effect-orchestration` with `di_effect_orchestration.workers`,
  the Temporal maintenance workers that only the removed tooling used. A project that needs the
  Temporal SDK declares `temporalio` itself.
- Removed the `datahub` extra of `di-effect-governance` with `di_effect_governance.catalog.datahub`
  and the example `datahub_integration`. The `openmetadata` extra installs `httpx` in place of
  `openmetadata-ingestion`, and `di-effect-governance[all]` installs `openlineage` and
  `openmetadata`.
- Removed the `kafka` and `rabbitmq` extras of `di-effect-orchestration` with the client factories
  that used them, which move to `di-effect-adapters`: request `di-effect-adapters[kafka]` or
  `di-effect-adapters[rabbitmq]`. `di-effect-data[kafka]` installs `di-effect-adapters[kafka]`,
  which holds the requirement on `kafka-python`.
- Removed the `fsspec` extra of `di-effect-data` with the filesystem helpers, which move to
  `di-effect-adapters`: request `di-effect-adapters[fsspec]`. `di-effect-data[api]` installs
  `di-effect-adapters[httpx]` and `di-effect-data[sftp]` installs `di-effect-adapters[sftp]`, which
  hold the requirements on `httpx` and `paramiko`.
- The extras of the removed distributions leave with them (fourteen, named above).

#### Breaking: module paths

Removed from the distributions that stay:

- `di_effect_core.exceptions.foundation`: `Error` is in `di_effect_core.exceptions.base` and
  `build_error_context` in `di_effect_core.exceptions.context`.
- `di_effect_core.runtime.fingerprints.filesystem`: split into
  `di_effect_core.runtime.fingerprints.filesystem_stats` (`path_stat_token`, `path_stat_tokens`,
  `append_path_stat_tokens`, `path_stat_fingerprint`),
  `di_effect_core.runtime.fingerprints.filesystem_content` (`file_content_digest`,
  `file_content_digests`) and `di_effect_core.runtime.fingerprints.filesystem_paths`
  (`resolve_fingerprint_path`, renamed `safe_resolve`).
- `di_effect_core.scope.runtime.cleanup` (`dispose_scope_instance`, `dispose_scope_instances`): a
  provider declares its teardown (see `Added`).
- `di_effect_core.injector.plan_cache.facade` (`PlanCacheFacade`): removed as redundant;
  `di_effect_core.injector.plan_cache.core` and `di_effect_core.injector.plan_cache.ops` hold the
  plan cache.
- `di_effect_core.normalize.projection.execution` and `di_effect_core.normalize.projection.model`
  (`project_mapping`, `project_mapping_list`, `apply_projection`, `projection_empty`,
  `ProjectionField`, `projection_field`, `projection_fields`): no successor;
  `di_effect_core.normalize.projection.mapping` stays.
- `di_effect_core.events.agent` (`AgentPulse`, `TelemetryEvent`) and `di_effect_core.events.stream`
  (`EventStreamCursor`, `EventStreamDescriptor`, `apply_event_stream_poll_contract`): no successor.
- `di_effect_governance.kernel` and `di_effect_governance.runtime.temporal`: no successor.
- `di_effect_governance.policy.access` (`AccessRule`, `AccessPolicy`, `resolve_access_context`,
  `evaluate_access`), `di_effect_governance.policy.access_decision` (`AccessDecision`) and
  `di_effect_governance.lineage.data_map` (`DATA_MAP_ROLES`, `DataMapViewResult`,
  `build_data_map_view`, `build_data_map_access_event`): the kit makes no access decision
  ([DR-0051](docs/decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md)). No
  successor: keep the check in the application or in the system that serves the data. The data-map
  snapshot of `di_effect_data.artifacts.snapshots.data_map` stays.
- `di_effect_cli.control_plane`, `di_effect_cli.command_plane`,
  `di_effect_cli.doctor.commands.bootstrap`, `di_effect_cli.doctor.commands.config_command`,
  `di_effect_cli.doctor.commands.format`, `di_effect_cli.doctor.output.values`,
  `di_effect_cli.doctor.runtime.command_support`, `di_effect_cli.doctor.runtime.config`,
  `di_effect_cli.doctor.runtime.current_checkout` and `di_effect_cli.doctor.runtime.surfaces`: they
  served the removed commands and options. No successor.
- `di_effect_core.runtime.resilience` (`RetryStrategy`, `CircuitBreaker`, `retry`, `with_timeout`,
  `guard`): use `tenacity` or `asyncio.timeout`. `di_effect_core.exceptions.runtime.timeouts`
  (`ResolutionTimeoutError`, `FactoryTimeoutError`), which nothing raised.
- `di_effect_core.serde.hooks` (`safe_encode_with_hooks`, `SafeJSONEncoderWithHooks`) and
  `di_effect_core.optional.hooks` (`optional_with_hooks`, which emitted `di.optional.resolve`): use
  `safe_encode`, `SafeJSONEncoder` and `optional`, whose `on_resolve` callback stays.
- `di_effect_core.types`: each generic declares its own type parameters with the syntax of Python
  3.12.
- `di_effect_core.ir` with its six modules, `di_effect_data.ir.translation.builder`
  (`translate_spec_to_ir`), `di_effect_data.ir.execution.runner` (`IRRunner`),
  `di_effect_data.ir.execution.parity` (`ParityHarness`) and
  `di_effect_adapters.database.execution.duckdb` (`DuckDBEngineAdapter`): the typed pipeline IR,
  which no runner used. The stored mapping that `build_pipeline_ir` builds and `emit_pipeline_ir`
  stores is the one pipeline IR.
- `di_effect_orchestration.stream.kafka`, `di_effect_orchestration.stream.rabbitmq` and
  `di_effect_data.io.streaming.kafka.consumer`: `create_kafka_consumer` and `create_kafka_producer`
  are in `di_effect_adapters.messaging.kafka`, and `create_rabbitmq_connection` in
  `di_effect_adapters.messaging.rabbitmq`.
- `di_effect_data.io.connectors.network.ftp`, `di_effect_data.io.connectors.network.sftp` and
  `di_effect_data.io.storage.filesystem`: the FTP and SFTP object helpers are in
  `di_effect_adapters.storage.ftp` and `di_effect_adapters.storage.sftp`, without the client
  resolvers `resolve_ftp_client` and `resolve_sftp_client`, and the filesystem helpers in
  `di_effect_adapters.storage.filesystem`.
- `di_effect_core.config.env` moved to `di_effect_stdlib.config.environ`,
  `di_effect_core.config.parse` to `di_effect_stdlib.casting.parse`, and
  `di_effect_core.runtime.effect` to `di_effect_core.effect.core`.
- `di_effect_stdlib.interop.serialization` (`json_dumps`, `json_loads` and the orjson, msgpack and
  msgspec helpers): use `json`. The empty package `di_effect_stdlib.serialization`.
- `di_effect_stdlib.io.windows_paths` (`normalize_windows_long_path`,
  `WINDOWS_LONG_PATH_THRESHOLD`): removed with Windows support. On macOS and Linux it returned its
  input, so pass the path on unchanged.

#### Breaking: names removed from modules that stay

- `di_effect_core.runtime.di`: `DiContext` and `di.use`. Register, resolve and run on the
  `Injector`; `@injector.register` registers a class as a decorator. `di.pure` and `di.injectable`
  stay.
- `Computation.metadata`, `Computation.policies` and `Computation.hooks`, which nothing read;
  `Computation.map` keeps the function and the dependency map.
- `di_effect_core.concurrency.asyncio.run_sync_callable`: call `asyncio.to_thread`;
  `gather_with_limit`, `map_async`, `BatchExecutor` and `bulkhead` of the same module: use
  `asyncio.TaskGroup` with an `asyncio.Semaphore`.
- `di_effect_core.result.safe.DEFAULT_SAFE_EXCEPTIONS`: call `captured`, or pass `exceptions=`.
- `di_effect_core.serde.core.SAFE_ENCODE_EXCEPTIONS`: `safe_encode` falls back for every
  `Exception`.
- The identifiers of the removed optional dependencies: `DEPENDENCY_ORJSON` and
  `DEPENDENCY_TENACITY` of `di_effect_core.optional.registry`, `DEPENDENCY_MSGPACK`,
  `DEPENDENCY_MSGSPEC` and `DEPENDENCY_ORJSON` of `di_effect_stdlib.registry`, and
  `ECOSYSTEM_PACKAGE_MSGPACK`, `ECOSYSTEM_PACKAGE_MSGSPEC`, `ECOSYSTEM_PACKAGE_ORJSON` and
  `ECOSYSTEM_PACKAGE_TENACITY` of `di_effect_core.optional._catalog.ids`.
- The module-level type variables `TSet` of `di_effect_core.collections.pset` and `SpecT`,
  `SpecT_contra`, `PlanT`, `PlanT_co`, `PlanT_contra`, `ResultT` and `ResultT_co` of
  `di_effect_core.compiler.spec_plan`: each generic declares its own type parameters.
- `di_effect_core.hooks.core`: `get_global_hooks` and its process-wide manager, the `encode`
  hookspec and `HookManager.call_hook_collect`. Register a plugin on the hook manager that you give
  to the injector it observes.
- `di_effect_core.events.payloads.optional_event`, and the event `di.optional.resolve`.
- `DEFAULT_RESOLUTION_TIMEOUT_MS` and `MAX_FACTORY_EXECUTION_TIME_MS` of `di_effect_core.constants`.
- `di_effect_stdlib.config.loaders.formats.dotenv.load_env_file_fallback`: call `load_env_file`.
  `parse_toml_mapping`, `load_toml_mapping` and `load_optional_toml_mapping` of
  `di_effect_stdlib.config.loaders.formats.toml`: call `tomllib`; the module keeps its writers.
- `di_effect_core.computation.marker_contracts.cached_signature` and its global cache: call
  `inspect.signature`.
- `di_effect_data.pipeline.dsl.steps`: `sql_step` and `dolphindb_step`, whose steps did nothing.
  Write a step whose own function calls `run_sql_step` of
  `di_effect_adapters.database.sql.execution.dispatch` with an executor. The two checks that only
  `sql_step` made leave with it: that `sql.dialect` matches the dialect of a `res://` identifier,
  and that a step whose resource is not a `res://` identifier names a dialect.
- `PipelineSpec.deterministic_edges()`: read `edges`.
- `SQL_MODE_FETCH` of `di_effect_adapters.database.sql.execution.modes`: use `SQL_MODE_EXTRACT`.
- `derive_run_id` of `di_effect_orchestration.runtime.export`, which nothing called.
- `di_effect_data.io.tabular.formats.csv.options`: `resolve_csv_reader_options`,
  `resolve_csv_writer_options`, `resolve_csv_pandas_options` and `resolve_csv_polars_options`.
  `resolve_csv_options` stays.
- `di_effect_stdlib.config.loaders.dispatch`: `register_config_loader`, `list_config_loaders` and
  `reset_config_loaders`; `di_effect_stdlib.config.sources.core`: `register_config_source`,
  `list_config_sources` and `reset_config_sources`. In 0.4.0 each raised a `RuntimeError` that named
  the successor: build an explicit registry with `build_config_loaders()` or
  `build_config_sources()`.
- `di_effect_orchestration.runtime.task_invocation.build_parser`: the module provides the Cyclopts
  application `app` in place of the argparse parser.
- `di_effect_cli.console.require_typer`, `di_effect_cli.doctor.output.serializers.format_value`,
  `di_effect_cli.presentation.dependencies.presentation_dependency_available`, and
  `build_resources_command_group` and `register_resources_command` of
  `di_effect_cli.resources.commands`, which provides the Cyclopts application `resources`.
- `di_effect_stdlib.io.paths.safe_resolve`: import
  `di_effect_core.runtime.fingerprints.filesystem_paths.safe_resolve`, the one path resolver.
- `INTEGRATION_KAFKA` and `INTEGRATION_RABBITMQ` of
  `di_effect_orchestration.runtime.integrations.registry`, and `DEPENDENCY_KAFKA` and
  `INTEGRATION_KIND_STREAM` of `di_effect_data.runtime.integrations.registry`: the records of
  kafka-python and pika are `DEPENDENCY_KAFKA` and `DEPENDENCY_RABBITMQ` of
  `di_effect_adapters.integrations.registry`.
- `DEPENDENCY_HTTP_API`, `DEPENDENCY_FTP`, `DEPENDENCY_FSSPEC`, `DEPENDENCY_SFTP`,
  `INTEGRATION_KIND_NETWORK` and `package_dependency_ids` of
  `di_effect_data.runtime.integrations.registry`: the records of httpx, fsspec and paramiko are
  `DEPENDENCY_HTTPX`, `DEPENDENCY_FSSPEC` and `DEPENDENCY_SFTP` of
  `di_effect_adapters.integrations.registry`; FTP, from the standard library, has no record.
  `DataRuntimeDependency.package` is required, since every data record names a distribution.
- `data_runtime_dependency_available` and `require_data_runtime_dependency` of
  `di_effect_data.runtime.integrations.dependencies`, whose callers moved to `di-effect-adapters`:
  use `data_runtime_optional_dependency`, or the adapters functions for the moved libraries.
- `call_with_params`, `resolve_run_inline` and `resolve_run_file` of
  `di_effect_adapters.database.dolphindb.script`, with the runner's fallbacks to `runScript` and
  `runStream`, which the client does not have: the runner runs script text with the session's `run`.

#### Breaking: metadata keys

- `access.role`, `access.actor` and `access.env` leave the policy registry of `di-effect-data`: a
  role declared in pipeline metadata is not an identity. No successor.
- `pipeline.ir.hash`, `query.ir.logical.hash` and `query.ir.physical.hash` leave the registry:
  emission computes the IR hashes, and an author's value was a second source of them. The data map
  takes them from the stored payloads.
- The registry's version becomes 3.0.0, which every IR envelope records as
  `policy.registry.version`; 0.4.0 shipped 1.0.0. A pipeline that still declares a key that left
  gets the warning for an undeclared key, or an error in strict mode; remove it from its metadata.

#### Repository content

- Removed every directory under `tools/` except `integration`: the stacks `airflow`, `bi`,
  `dagster`, `datahub`, `dbt`, `dolphindb`, `dolphinscheduler`, `monitoring` and `prefect`, and
  `agentic`, `autonomy`, `data_map`, `likec4` and `mcp`. Nothing that is kept starts or reads them.
- Removed `.config/env/integration/`, the SQL Server service and the bootstrap services of the
  integration stack, and the Marquez stack `tools/lineage/` with its service test. `tools/` gains
  the OpenMetadata 2.1.1 stack and the OpenTelemetry Collector stack; `tests/services/openmetadata`
  and `tests/services/telemetry` prove the catalog, lineage and telemetry code against them.
- Removed the generated `requirements.txt` of every package. The package manifests and `uv.lock`
  state the dependencies.
- Renamed the example `examples/data_platform/governance/catalog_access.py` to
  `catalog_governance.py`; it no longer builds an access view. The compliance example no longer
  evaluates access, and its audit events name one actor, the service account `svc-di-effect`.

### Fixed

- The OpenTelemetry plugin of `di-effect-observability` turns on once the API and the SDK import; it
  used to stay off until the application imported `opentelemetry.trace`, and kept that failure for
  the process. Each span starts under the plugin's newest open span, or under the application's
  current span, so a resolution inside another, and a resolution or computation inside a scope, is
  its child; two plugins on one hook manager keep their own spans. The event of a slow dependency is
  added before its span ends instead of being lost, and an attribute without a value is left out.
- `di-effect-core` emits `di.scope.enter` once a scope has been entered, so every enter event has
  its exit event; a scope whose entry fails used to emit an enter event without an exit event.
- The KS drift check (`di_effect_data.quality.builtin.check_drift_ks`) measures the largest gap
  between the two empirical distributions after all observations at each distinct value, so tied and
  repeated values count in full: reference 1, 1, 2, 2 against current 1, 2 has distance zero.
- `di_effect_stdlib.io.text.write_text` refuses content that begins with a UTF-8 byte order mark
  before it opens the file; it used to open the file for writing first.
- An API source (`di_effect_data.io.connectors.network.api.plan`) honours a retry setting of `0`
  given in its metadata; the parameter or the default used to replace it.
- The quant daily example (`examples.data_platform.quant.daily_factor_pipeline`) could not run
  against a real MySQL or DolphinDB. Its SQL resource `a-share-daily` selected columns its table
  lacks and used a parameter style the driver refuses; its run context took midnight as the as-of
  time, before any row of the day existed; its DolphinDB templates were read from a directory that
  had moved, and the script `quant-factor-daily` no longer defined the function the example calls.
  The resources match the example again, a daily run is as of the 16:00 close, and the templates
  resolve through their resource URIs.
- `di_effect_governance.lineage.openlineage.emit_openlineage_event` could not emit through the real
  OpenLineage client, which accepts only the event classes of its SDK and refuses a mapping; only
  doubles had exercised it. It now rebuilds the payload as the SDK's run event. It needs the
  `openlineage` extra also when a client is passed, and the SDK refuses a run id that is not a UUID
  and an event type it does not know.
- The DolphinDB runner could not pass parameters to the real client: it handed the mapping to
  `Session.run` as a function argument, which failed and closed the session for every later call.
  The DolphinDB sink with a client never passed its rows to its script. Both now reach the script as
  session variables, and service tests run the source and the sink against the server.

---

## [0.4.0] - 2026-05-14

### Changed

#### Package impact summary

- `di-effect-tooling` and [`di-effect-cli`](packages/di-effect-cli/README.md): major governance and
  operator runtime convergence across task worktree lifecycle, control-plane readiness, MCP
  bootstrap scope, closeout auditing, hosted CI repair, and decision-record automation.
- [`di-effect-core`](packages/di-effect-core/README.md),
  [`di-effect-data`](packages/di-effect-data/README.md), and
  [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): no new runtime API break
  is introduced by the release cut; the release train version and internal dependency floors advance
  together to `0.4.0`.
- `di-effect-surface`, [`di-effect-adapters`](packages/di-effect-adapters/README.md),
  `di-effect-ai`, [`di-effect-governance`](packages/di-effect-governance/README.md),
  [`di-effect-observability`](packages/di-effect-observability/README.md), `di-effect-security`,
  [`di-effect-test`](packages/di-effect-test/README.md),
  [`di-effect-stdlib`](packages/di-effect-stdlib/README.md), and `di-effect-contracts`: release
  metadata and internal dependency floors are aligned to the same `0.4.0` train.

#### Other changes

- Decision-record governance now has registry-backed family discovery, generated ADR/DEC indexes,
  dependency maps, coverage matrices, changelog projections, review reports, transaction-backed
  update helpers, and stricter decision-version guard behavior.
- Control-plane coordination now bounds high-cardinality Chronicle payloads, supports explicit
  compaction, preserves stale peer-state evidence without rewriting source rows, and fails closed on
  dirty peer worktrees or mutation-disabled markers.
- Task-worktree closeout now distinguishes landed, retained, preserved, dirty, and residual local
  state; clean manually reviewed residual task worktrees require explicit preservation before
  deletion.
- Task-worktree post-create responsibilities are split by concrete role, and default worktree
  creation initializes control-plane state without implicitly syncing MCP clients or preparing the
  MCP venv.
- Onboarding, architecture, runbook, package metadata, generated registry, and OpenSpec docs are
  reworked around the current tracked SSOT and local-first operator workflow.

#### Release

- Advanced all tracked package versions, repo-root tooling metadata, regenerated package
  requirements, and internal release-train dependency floors from `0.3.1` to `0.4.0`.

### Fixed

- Hosted CI, GitLab-local, pre-push, docs, gitleaks, shfmt, markdown, and Python portability lanes
  were hardened so local and hosted proof paths use the same tracked command surfaces.
- Post-checkout MCP convergence no longer creates missing repo-local MCP targets as a side effect of
  ordinary branch checkout.
- Decision authoring and conflict tests now seed the tracked decision-family registry instead of
  relying on implicit directory discovery.
- Release and docs checks exclude local-only generated catalog navigation residue, preventing stale
  ignored files from producing documentation warnings.
- Worktree parsing handles older Git/Python lanes where `git worktree list --porcelain` omits lock
  metadata by falling back to linked worktree admin files.

---

## [0.3.1] - 2026-04-18

### Changed

#### Package impact summary

- `di-effect-tooling` and [`di-effect-cli`](packages/di-effect-cli/README.md): major operator-facing
  convergence around work-tracking env parsing, host-env bootstrap, command surfaces, and policy
  surfaces.
- [`di-effect-data`](packages/di-effect-data/README.md): major runtime contract tightening; IR
  emission is now always on for pipeline compile/export flows.
- [`di-effect-core`](packages/di-effect-core/README.md): breaking DSL/runtime alias cleanup; callers
  must move to canonical `di.pure`, `di.use`, and `flat_map` surfaces.
- `di-effect-surface`, [`di-effect-adapters`](packages/di-effect-adapters/README.md), and
  [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): transport, session, and
  source naming is tightened around canonical `api_source`, session scope, and `module` semantics.
- Repo operator surface: bootstrap-safe local environment setup now converges on
  `di-effect env apply`, `di-effect env install`, and `di-effect env python --ensure`; repo-local
  `uv` / Poetry style setup is no longer a primary documented path.

#### Breaking

- Removed public historical work-tracking env helper APIs and the public historical-provider env
  parser surface; no public second-authority env parser remains supported.
- IR emission is mandatory; removed `DI_EFFECT_IR_MODE`, IR mode switching, and `ir.mode` envelope
  field. IR artifacts always attach to pipeline compile/export.
- Removed session alias APIs: `tenant_scope`, `enter_session_scope`, and `enter_tenant_scope`
  (session scope only).
- Removed DI DSL alias helpers `di.value` and `di.bind`; use `di.pure` and `di.use`.
- Removed `Effect.bind` alias; use `flat_map` (operators remain).
- Removed IO spec alias `http_source`; use `api_source`.
- Removed perf alias `fuse_maps_async`; use `fuse_maps_sync`.
- Removed DolphinDB `dolphindb_module` parameter; use `module`.
- Removed deprecated matrix runner; use current matrix profiles.
- Removed test matrix gating in the test harness.
- Renamed non-canonical artifact path lint to `check_noncanonical_artifact_paths.py`; cache envs are
  now `DI_EFFECT_ARTIFACT_PATHS_CACHE` / `DI_EFFECT_ARTIFACT_PATHS_CACHE_PATH`.
- control-plane agent configs are TOML-only; JSON config loading removed (convert JSON configs to
  TOML manually).
- Removed the retired resource-root alias; use `DI_EFFECT_RESOURCE_ROOTS`.
- Integration bootstrap envs renamed to `MYSQL_BOOTSTRAP_USERS` and `DOLPHINDB_BOOTSTRAP_PASSWORDS`.
- Default IR CAS root moved to `var/artifacts/ir-cas` (override with `DI_EFFECT_IR_CAS_ROOT`).
- Removed the retired bootstrap recipe printer; use `di-effect env apply` for full host-env
  convergence and `di-effect env install` when only requirements installation is needed.

#### Other changes

- Historical work-tracking runtime readiness, bootstrap env normalization, MCP template rendering,
  repo-local env overlay loading, and tools env alias generation now share one typed internal config
  resolution path.
- `di-effect env install` now rides the same canonical requirements-management logic, so clean
  interpreters can resolve lockfile-backed installs without loading the shared CLI runtime first.
- Command-surface shells no longer keep compatibility-only private helper aliases once tracked
  callers have moved; package owners now hold the real helper coverage.
- The canonical host-env substrate now self-hosts from `di_effect_tooling.repo.host_env.contract`
  and `di_effect_tooling.repo.host_env.runtime.reconciliation`; the public surface is
  `di-effect env ...`, and `just env-help` no longer points at retired bootstrap tool aliases.
- `di-effect env python --ensure` now ensures interpreter availability and the locked dev
  requirements proof before printing the canonical interpreter path.
- The tracked host-env substrate no longer installs `requirements-dev.txt` implicitly from a
  repo-local env file; `env apply` now materializes the canonical `pixi` environment, writes a
  shared requirements-sync proof, and `env doctor` validates that proof for the current
  lock/interpreter.
- Removed compatibility-only `di_effect_tooling.repo.commands.env.host_env_contract`; tracked code
  and tests now import the package-owned host-env contract helpers directly.
- Public onboarding, runbook, and README environment surfaces now converge on the tracked canonical
  host env; repo-local `uv` / `pip + venv` / Poetry dev bootstrap flows are no longer documented as
  primary development setup.
- `di_effect_tooling.cli.runtime.entrypoint` now defers `click` and `typer` imports until CLI-only
  paths actually touch them, so repo-local validation helpers can load without pulling CLI
  frameworks into minimal proof environments.
- Removed repo policy alias residue `layered_defaults_policy.py`, `internal_imports_policy.py`, and
  `check_layered_defaults.py`; use the canonical action-profile and import-boundary contract
  surfaces only.

---

## [0.3.0] - 2026-02-20

### Added

- Core helper `context_builder` for scope bindings.
- Core parsing helpers for shared string/JSON parsing.
- Core helper for shared map-backend conversion.
- Root artifact guard for non-canonical cache/report outputs (SSOT-23).
- Tools state guard to keep [`tools/`](tools/README.md) config-only (SSOT-24).
- Tools state normalization helper for moving runtime data into `var/tools/` (RUN-52).
- Orchestration adapters for Dagster, Prefect, and DolphinScheduler.
- Shared orchestration export helpers for adapter implementations.
- Orchestration optional availability helpers for Airflow/Dagster/Prefect/DolphinScheduler.
- AI adapters for LangChain, LlamaIndex, and MCP tooling.
- MCP client helper in di-effect-surface.
- di-effect-data runtime helpers (`AdapterContext`, `unwrap_result`).
- Built-in data quality check catalog in di-effect-data (row_count/schema/drift).
- Governance adapters for DataHub/OpenLineage (optional).
- Event adapters for Kafka/Postgres (optional).
- Minimal WSGI service example with di-effect web request scoping.
- WSGI smoke-test runner and integration coverage for the example service.
- Assembly dependency gate to enforce SSOT package boundaries.
- Internal import gate to ensure declared dependencies match code usage.
- BOM gate to prevent encoding drift in sources and docs.
- Optional dependency gate now scans require_optional usage.
- Policy runner script consolidates SSOT and dependency gates.
- Coverage cases for dict casting edge paths (empty iterable + invalid pairs).
- Doc validation scripts for SSOT docs (anchors, version history, language-boundary scan, counts,
  architecture).

### Changed

#### Package impact summary

- [`di-effect-core`](packages/di-effect-core/README.md): the runtime, DI, computation, and graph
  foundation was reset around the new package structure and explicit binding model.
- [`di-effect-stdlib`](packages/di-effect-stdlib/README.md): optional utility surfaces were narrowed
  into explicit capability modules.
- [`di-effect-data`](packages/di-effect-data/README.md): pipeline DSL, runtime IO, data quality
  catalog, graph projection, and runtime helper surfaces became first-class release subjects.
- `di-effect-surface`, [`di-effect-adapters`](packages/di-effect-adapters/README.md), and
  [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): these became the
  canonical integration hosts for transport, data access, and workflow/stream execution.
- [`di-effect-observability`](packages/di-effect-observability/README.md),
  [`di-effect-governance`](packages/di-effect-governance/README.md), and `di-effect-ai`: higher-tier
  observability, governance, and AI adapters joined the same release train.
- [`di-effect-cli`](packages/di-effect-cli/README.md), `di-effect-tooling`,
  [`di-effect-test`](packages/di-effect-test/README.md), `di-effect-security`, and
  `di-effect-contracts`: supporting CLI, automation, proof, security, and provider-neutral contract
  surfaces were aligned to the same architectural reset.

#### Architecture

This release represents a **complete architectural refactor** establishing the production-ready
di-effect ecosystem with 30 packages across 5 tiers.

##### Core Principles (Tao -> Contracts -> Tools -> Applications)

- **Tao**: First principles and invariants (SSOT, MECE, DRY, SOLID)
- **Contracts**: Runtime contracts (Result/Effect/Computation, DI graph, scope)
- **Tools**: Composition tools (specs, adapters, utilities)
- **Applications**: Solution verticals (data platform, ML, AI, governance)

##### Ecosystem Structure

- **Tier 1 (Core)**: di-effect-core - runtime engine
- **Tier 2 (Domain)**: 11 packages (fp, data, perf, async, validators, test, cli, text, security,
  serialization, system, collections)
- **Tier 3 (Integration)**: 3 canonical packages (surface/adapters/orchestration)
- **Tier 4 (Advanced)**: 6 packages (distributed/dataframe/reactive/events/saga/observability)
- **Tier 5 (Enterprise)**: 5 packages (`dataeng/governance/ai/api/orchestration`)

#### Quality Metrics

- ✅ **96.31% test coverage** (1436 tests, all passing)
- ✅ **Zero ruff lint issues** (422 files checked)
- ✅ **Zero mypy type errors**
- ✅ **Zero complexity warnings**
- ✅ **27 automated policy gates** (all passing)

#### Performance Baselines (Python 3.12, Windows)

- Singleton cache hit: **5.7 μs** (174K ops/s)
- Simple resolution (2-level): **39.6 μs** (25K ops/s)
- Deep resolution (5-level): **51.7 μs** (19K ops/s)
- Wide resolution (5-dep): **45.6 μs** (22K ops/s)

#### Documentation

- **157 SSOT markdown files** with complete alignment
- Testing strategy: [`docs/guides/reference/testing-strategy.md`][implementation-testing-strategy]
- Benchmark guide: [`tests/benchmarks/README.md`](tests/benchmarks/README.md)
- Migration guide: [`docs/guides/usage/migration-guide.md`](docs/guides/usage/migration-guide.md)

#### Other changes

- Web/stream/db scope helpers now use `context_builder`.
- Persistent map conversion is centralized via `di_effect_core.runtime.maps.backend`.
- Airflow adapter export now uses shared orchestration helpers.
- Airflow adapter now uses the shared orchestration optional loader.
- Optional dependency import error handling is centralized via
  `di_effect_core.optional.require_optional`.
- AdapterContext now lives in `di_effect_data.runtime` (imports updated).
- gRPC optional dependency resolution now targets the `grpcio` distribution.
- Web adapter header normalization now uses stdlib header mapping helpers.
- Perf parallel helpers now use a module-level callable for joblib compatibility.
- stdlib casting now accepts iterable key/value pairs when casting to dict.
- Perf caching now uses a shared cache-hit resolver for consistent behavior.
- compat patch imports now use explicit submodule paths (no package-level import indirection).
- package imports now use explicit submodule paths to avoid package-level aggregation.
- stdlib parsing helpers now live in `di_effect_core.config.parse` (no stdlib re-export).
- PipelineSpec/Builder now infer edges from step `inputs/outputs`, merging with explicit edges
  before falling back to linear chaining.
- PipelineBuilder edges/connect/fanout accept step references (callables or StepSpec) to reduce name
  duplication.
- Observability logging now safe-encodes event payloads/context for structured output.
- Observability JSON formatter now safe-encodes data objects before serialization.
- Data platform PoC examples now rely on edge inference from inputs/outputs where applicable
  (reduced edge duplication).
- Ecosystem plan dependency tables now reflect compat/stdlib usage across tiers.
- Internal package dependencies aligned with actual imports (add compat where used, drop unused
  deps).
- Benchmark baseline refreshed on Python 3.13.
- Cycle detection measurement now excludes import overhead for steadier timing.
- Policy runner now regenerates the policy appendix from the in-repo registry.
- SSOT docs are maintained in-repo; upstream tooling and flags removed.
- Policy runner now enforces SSOT doc checks (anchors, version history, language-boundary scan,
  counts, architecture).
- Env bootstrap and layout now route virtualenvs under `var/venvs` (root `.venv`/`venv` guarded).
- Policy registry JSON export now skips rewrites when unchanged.
- Computation now carries `map_backend_selection` and rebuilds metadata/dep maps with explicit
  backend selection.
- Global MapBackend selection and stdlib config registries were removed; pass
  selections/sources/loaders explicitly.
- DI DSL binding is explicit: `di.use(...)` now returns a bound facade; assign it (e.g.,
  `di = di.use(injector)`) before `@di.register`, `di.resolve`, or `di.run`.

#### Breaking Changes

- **Complete architectural refactor** from previous versions
- All import paths updated to new package structure
- DI DSL binding now explicit: `di = di.use(injector)` required before usage
- Global MapBackend selection removed; pass selections explicitly
- `CircularDependencyError` removed; use `DependencyCycleError` exclusively
- Package-root re-exports removed in `ai/api/dataeng/governance`; import modules directly
- OpenAI adapter supports only `client.chat.completions.create` interface

#### Benchmark Infrastructure

- ✅ Restored benchmark tests (9/9 passing)
- Storage: `var/benchmarks/` (no root artifacts)
- Separate execution from normal tests (resolves xdist conflict)
- Comprehensive documentation: [`tests/benchmarks/README.md`](tests/benchmarks/README.md)
- Baseline management scripts:
  `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py`
  (implementation),
  `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py` (implementation)

#### Python Runtime

- **Supported**: Python 3.12-3.13
- **Tested**: Python 3.12-3.13 (full matrix in `tox.ini`)
- **Default dev**: Python 3.12

### Fixed

- Fix orchestration minimal example annotations to avoid runtime NameError for PipelineSpec.
- Restore module docstrings after BOM cleanup to avoid SyntaxError in core/tests.
- Fix SSOT references to ecosystem plan to target the local planning doc.

---

## [0.2.0] - 2026-01-31

### Added

- Core normalization helper `normalize_str_sequence` (SSOT for string sequences).
- Unified resilience guard chain in `di_effect_core.runtime.resilience.guard`.
- Tier 3 baseline packages: di-effect-surface, di-effect-adapters, di-effect-orchestration (scope
  helpers).
- Web request context builders for headers/ASGI/WSGI.
- Stream context builders for headers/message objects.
- DB transaction scope helpers (sync + async).
- Cloud boto3 session helper (optional dependency).

### Changed

- Data pipeline and metadata normalization now reuse core `normalize_str_sequence`.
- `RetryStrategy` is now immutable (`attrs.frozen`) with normalized `retry_on`.
- Hook emission and computation wrapper now short-circuit when no listeners are registered,
  improving hot-path performance.
- Execution plans now pre-split precompiled/lazy/dynamic dependencies for faster plan execution.
- Removed `CircularDependencyError` alias; use `DependencyCycleError` exclusively.
- Removed package-root re-exports in `di-effect-ai/api/dataeng/governance`; import modules directly.
- OpenAI adapter now supports only the new `client.chat.completions.create` interface.
- Version bump to 0.3.0 across packages.

### Fixed

- Event timestamps now use UTC-aware `now()` internally to avoid `datetime.utcnow` deprecation while
  preserving naive UTC output.

---

## [0.1.0] - 2026-01-28

### Added

- Core + extension packages in a single monorepo (core, stdlib, fp, data, perf, async,
  observability, test, orchestration).
- SSOT docs under docs/ssot.
- Full test matrix support for Python 3.12-3.13 with 100% line and branch coverage.
- Benchmark runner and baseline comparison utilities.

### Changed

- Package dependency graph aligned to direct imports from canonical package owners (no re-export
  layers).
- Policy registry JSON and Policy DSL - Metadata Keys are generated from a single SSOT source.

### Fixed

- N/A (initial release).

[implementation-testing-strategy]: docs/guides/reference/testing-strategy.md
