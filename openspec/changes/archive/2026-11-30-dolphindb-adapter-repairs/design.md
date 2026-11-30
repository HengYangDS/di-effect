# Design: Repair The DolphinDB Adapter Against The Real Client

## Context

See `proposal.md` for why and what. The facts below were read on 2026-11-30 at `dev` commit
`c8f38f7de`, in the source of the locked client `dolphindb` 3.0.6.2, and in one trial against the
pinned image `dolphindb/dolphindb:v3.00.6` on that day.

- Runner. `run_dolphindb_script` (`database/dolphindb/script.py`) prefers `runFile` and falls back to
  the first of `run`, `runScript` and `runStream`; `call_with_params` passes a parameter mapping as a
  second positional argument, then as keywords, then drops it; both paths raise "DolphinDB did not
  return a result" for `None`. `DolphinDbSession.run_inline` (`sessions/wrapper.py`) repeats that
  rule.
- Client. `Session.run(script, *args, **options)` treats extra positional arguments as the
  arguments of a function named by `script`. `Session.runFile(filepath, *args)` opens the file on
  the client and calls `run` with its text, though its docstring speaks of a file on the server.
  `Session.upload(nameObjectDict)` defines one server variable per key. `runScript` and
  `runStream` do not exist. The constructor takes `enableASYNC`, and the deprecated keyword-only
  `enableASYN` overrides it; `protocol` is an integer, `PROTOCOL_DEFAULT = 0`, `PROTOCOL_DDB = 1`,
  `PROTOCOL_PICKLE = 2`, `PROTOCOL_ARROW = 3` (`dolphindb/settings.py`).
- Trial. A script that assigns or `undef`s returns `None`. `upload` of a dictionary with dotted
  keys, numbers, a nested dictionary and a list gives a `STRING->ANY DICTIONARY` whose values
  scripts read as `params["ddb.target.table"]`, `params["ddb.table.partition"]["buckets"]`; an empty
  dictionary is refused ("Empty Dictionary creation requires a specific type"). A list of row
  mappings uploads as an `ANY VECTOR`, a pandas DataFrame as an in-memory table that `tableInsert`
  appends. `undef` removes the uploaded variables. A function defined in the script does not see a
  session variable. A failed script leaves the session usable.
- Connectors. The DolphinDB source and the client-backed sink of `di-effect-data` call
  `client.run_script(resource_uri, params)`, where `params` always holds the target table and the
  other `ddb.*` metadata. The sink never hands its data to the client: `DolphinDbClient` declares
  `run_script(script_path, params)` alone. The four example pipelines that use the DolphinDB sink
  give it a `path`, so they write the JSON file, and only unit tests with doubles reach the client
  path.
- Configuration. `DdbSessionOptions.protocol` accepts any object and `_protocol_supports_compression`
  compares its text with names such as `PROTOCOL_DDB`; the session factory renames `enableASYNC` to
  `enableASYN` when a signature lists the latter.
- Scripts. The example `.dos` scripts read no parameter; `quant-factor-daily.dos` ends with
  `defined([...], DEF)` so that the runner sees a value.

## Goals / Non-Goals

Goals: a script runs through the client's documented surface; a script without a result succeeds;
a script receives its parameters and, for the sink, its data by name; the protocol options are the
client's own constants; service tests prove each of these against the pinned server.

Non-goals: the Arrow protocol, the Python Parser, the storage layout of the quant daily example,
the image tag, and a consumer outside this repository (proposal, Out of scope). The `defined(...)`
line of the factor script stays: it is now harmless, and the example is not this Change's subject.

## Decisions

### 1. A script without a result is a successful run

The runner returns whatever the client returns, `None` included. A caller that needs a value says
so by checking it: the DolphinDB source raises "dolphindb source script returned no result" when
its script returns `None`, because a source without rows is not a read. No other caller needs a
value. The unit tests that pinned the old rule assert the new one.

Compared: a flag on the runner (`expect_result=True`), which puts the source's rule in the adapter
and adds a parameter that one caller uses.

### 2. Inputs reach a script as named server variables (O66)

Before it runs a script, the runner uploads a parameter mapping that is not empty as one dictionary
variable `params`, and the sink's data as one table variable `data`; a list or tuple of row mappings
becomes a pandas DataFrame first, which the client uploads as a table, and any other value is
uploaded as it is. After the run, successful or not, the runner `undef`s each variable that it
uploaded, so that a session that a pool reuses keeps no input of an earlier call. When the script
fails and that removal fails too, the script's error is raised with the removal's failure as a
note; after a successful script, the removal's failure is raised. An empty mapping is not uploaded:
the client refuses it, and a script that reads `params` then fails by name. An empty list of rows
is refused, because a table without rows has no columns; the sink with a client runs no script when
it has no rows, and writes zero rows. A script
reads the variables at its top level and passes them to its functions as arguments, because a
function does not see a session variable.

The owner chose this on 2026-11-30, over the admitted text's two forms. Compared:

- The function-call form (`run("f", value)`): every script defines a function whose arguments are
  positional, so a mapping's keys are lost and the source spec's metadata keys cannot name them.
- Rendering values into the script text: the adapter would quote every type that DolphinDB parses,
  and a value that holds script text would run.
- Uploading each key as its own variable: the keys are dotted (`ddb.target.table`), which no
  DolphinDB name may be.

`DolphinDbClient.run_script` gains a keyword-only `data`, which the sink passes and the source
does not. The adapters' `dolphindb` extra declares `pandas`, at the floor that the `pandas` extra
of `di-effect-data` writes, because the runner imports it; the client already requires it.

### 3. The runner keeps the client's documented surface only

A script file is read by the runner and its text run with `session.run`, the one path that both
the inline call and the client's own `runFile` take. `call_with_params`, `resolve_run_inline` and
`resolve_run_file` leave, with the fallbacks to `runScript` and `runStream`; `DolphinDbSession`
and the reuse client run scripts through the same function. A session object without `run`
raises `AttributeError` from the call itself.

### 4. Configuration passes the client's constants

`DdbSessionOptions.protocol` is one of the integers 0 to 3, the client's `PROTOCOL_*` constants, and
anything else is refused with the four names; compression is accepted with `PROTOCOL_DEFAULT` or
`PROTOCOL_DDB`, as the client documents. The alias from `enableASYNC` to `enableASYN` leaves with the
alias mechanism of the factory, which had no other entry. `parser` and `sql_std` keep their
handling: the client accepts its own names and enums for them, and the study found no defect there.

### 5. Service tests prove the paths against the pinned server

`tests/services/heavy/test_dolphindb.py` gains four tests, run by `nox -s services -- tests/services/heavy`:
a script without a result returns `None` through `run_dolphindb_script`; a script reads `params`;
the source reads a table that a script selects by `params["ddb.target.table"]`; and the sink, with
a `DolphinDbSession` as its client, appends rows that a read then returns. Two scripts join the
examples pack for them, `ddb/examples/io/read-table.dos` and `ddb/examples/io/append-rows.dos`,
added with `di-effect resources add`, which refreshes the registry and the lock.

## Who Relies On What Changes

- Code: `script.py`, `sessions/wrapper.py`, `sessions/protocol.py`, `sessions/reuse/client.py`,
  `sessions/factory.py` and `config/connection/session.py` of `di-effect-adapters`; the source and
  the sink of `di-effect-data`; the quant daily example, which calls the runner with an empty
  mapping and is unchanged by it.
- Tests: the unit tests of the runner, the wrapper, the reuse client, the factory and the session
  options; the connector tests of `di-effect-data`; the heavy service tests.
- Names removed: `call_with_params`, `resolve_run_inline` and `resolve_run_file` of
  `di_effect_adapters.database.dolphindb.script`.
- Pages: `docs/guides/data-platform/connectors/sql-and-dolphindb.md` and
  `rdbms-to-dolphindb.md`, where they say how a script receives parameters; the changelog.

## Files Shared With Other Changes

- `data-platform-companion-services`: none of these files.
- `decision-record-amendments`: none; the study `docs/research/dolphindb-ecosystem.md` gets its
  status line from this Change when it lands.

## Risks / Trade-offs

- Every call with parameters or data makes one more round trip for `upload` and one for `undef`;
  in the trial each small call took a fraction of a second over loopback. A pipeline that runs a
  script per row would feel it; the source and the sink run one script per step.
- The variable names `params` and `data` are reserved for scripts that the adapter runs; a script
  that assigns either overwrites the input it was given.
- A caller that relied on the error for a script without a result no longer gets it; the
  changelog says so.

## Migration Plan

A script that read its parameters some other way read none, because no path delivered them; the
example scripts read none. A protocol given as a name now fails with the four constants' names.

## Open Questions

None.
