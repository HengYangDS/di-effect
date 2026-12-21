# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- `dolphindb/archive.py` (`DolphinDbArchiveSource`) and `dolphindb/lakehouse.py`
  (`DolphinDbLakeSource`, `DolphinDbWarmBackTarget`) bind a DolphinDB DFS table to a session the
  same way: validated `database` and `table` params, the `t = loadTable(...)` script prefix, the
  `temporalParse(...)` day value, `describe()`, `partitions()`, the `schema(t).colDefs` type
  lookup and the once-per-declaration check. The sources differ in which DolphinDB types their
  declarations accept and in the error they raise (`ArchiveError` against `LakeError`).
- `tests/unit/di_effect_data/io/storage/lakehouse/test_export.py` and `test_warmback.py` define
  the same `FIRST`, `SECOND`, `TODAY` constants and the same `MemorySource` test double, with two
  slightly different `MemorySource` constructors.
- `tests/_lakehouse.py` is already the shared helper module for the lakehouse tests, and
  `tests/_archive.py` holds an analogous `MemorySource` for the archive tests.

## Goals / Non-Goals

**Goals:**

- One owner for the DolphinDB table binding and script scaffolding, shared by the archive source
  and the lakehouse source and holder.
- One owner for the lakehouse unit tests' day constants and in-memory source.
- Identical observable behaviour: every script text, param dict, error type, error message and
  public signature stays as it is.

**Non-Goals:**

- Unifying the two declarations (`ArchiveDataset`, `LakeDataset`) or their column type rules.
- Changing the archive source's column type table or the lakehouse source's decimal scale rule.
- Touching the ClickHouse connectors or the heavy service test's fixtures.

## Decisions

### D1 — A shared `DolphinDbTable` base in `dolphindb/table.py`

`table.py` holds `TABLE_SCRIPT`, `DAY_SCRIPT`, `KIND_TYPES` (the common kind-to-types table),
`DolphinDbInlineClient` (moved here from `archive.py` and `lakehouse.py`), the `DeclaredDataset`
protocol the scaffolding reads and `DolphinDbTable`. `DolphinDbTable` owns the validated location
params (`database`, `table`), `describe()`, `_run()`, the column-type lookup, the
checked-declaration set and the select-one-day script. `DolphinDbTableSource[DatasetT]` adds
`partitions()` and the `_check()` template: it reads the column types once per declaration, asks
the subclass's `_type_problems()` for the problems and raises the subclass's error.

Each source implements `_type_problems()` with its own rules and sets `_error` to its error type;
the archive error and the lake error classes stay where they are. Both sources keep the constructor
signature `(client, *, database, table)`. `DolphinDbWarmBackTarget` extends `DolphinDbTable` for
the binding, script runs and inherited `describe()`; it validates its `ledger` after the base, so
the param key order and validation order (`database`, `table`, `ledger`) stay as they were.

Alternative: a free-function module taking a client and params on every call. Rejected because
every call site would repeat the client, params and cache, which is the duplication being removed.

### D2 — The protocol accepts the holder's `data` keyword

`DolphinDbInlineClient.run_inline` is declared with the optional `data` keyword the warm-back
holder passes. The archive source calls it without `data`, and the archive unit test's scripted
client accepts and ignores `data`, matching the real session's signature.

### D3 — Test helpers live in `tests/_lakehouse.py`

`FIRST`, `SECOND`, `TODAY` and `MemorySource` move to `tests/_lakehouse.py`. `MemorySource` takes
the days as one sequence, defaulting to the three days, and keeps `rows`, `describe()`,
`partitions()` and `fetch()`. `test_export.py` keeps its `_source()`, `_kind()`, `_manifest()` and
`_day_count()`; `test_warmback.py` keeps `MemoryTarget`, `exported()` and `_stamp()`.

## Risks / Trade-offs

- **The shared binding could change a script or message by accident.** The existing connector unit
  tests pin the exact script strings, params and error messages of both sources and the holder;
  their assertions stay unchanged and must pass.
- **A base class with an `_error` class attribute hides which error a method raises.** `_check`
  exists only on `DolphinDbTableSource`, whose two subclasses each set `_error`; the type checker
  reads `_error` from the base.
- **The archive test's scripted client changes signature.** It gains the optional `data` keyword
  so it satisfies the shared protocol; its recorded calls and every assertion stay the same.
