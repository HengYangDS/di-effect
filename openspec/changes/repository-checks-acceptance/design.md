# Design: Repository Checks Acceptances

## Context

Three declarations carry the capability: `.config/checks/ruff/ruff.toml` (the repository's lint),
`.ethos/profile.toml` (the proof's gates) and `noxfile.py` (the sessions the gates run). Nothing in
`tests/unit/repository/` compares them, and no test proves the two behaviours the scenarios name —
that a silenced rule is reported by the repository's own session, and that a setup which cannot
render fails.

## Goals / Non-Goals

Goals: each scenario names a test that fails when its clause breaks; the tests read the same
declarations the tools read, so a change to either side surfaces rather than being restated.

Non-goals: changing a gate, a session or a lint rule; running the DuckLake acceptance in the unit
suite.

## Decisions

### D1 — Two scenarios run the real tool on a fixture

`an overlong line is reported locally` and `a setup that cannot render fails the proof` are about a
tool's behaviour, not about a declaration. The first runs `ruff` with the repository's configuration
over a temporary file holding a line longer than 100 characters inside a string, and asserts the
report names it; the second runs `mise run --dry-run` over a temporary task that cannot render and
asserts a non-zero exit. Reading the configuration alone would pass while the tool disagreed, which
is the failure these scenarios exist to prevent.

The tests need `ruff` and `mise` on `PATH`. Both CI pipelines install the toolchain before the
proof, and the unit suite runs inside it; a missing tool fails the test with the command it tried,
rather than skipping.

### D2 — The conflict obligation binds to the integration test, not to a fixture

`a broken write-conflict obligation fails the proof` names
`tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused`.
That module runs only when the acceptance names a catalog and a data directory, so a unit test cannot
execute it; binding it to a fixture of my own would prove a neighbouring fact. The acceptance line
names the obligation itself, and the proof's `ducklake-acceptance` gate runs it.

### D3 — The remaining scenarios read the declarations

`the declared setup is rendered by the proof`, `the proof runs the acceptance against a catalog it
creates` and the requirement that a local check does not silence a gate's rule are read from
`.ethos/profile.toml`, `.config/checks/ruff/ruff.toml` and `noxfile.py`: the gate's command must name
the task the pipelines run, the DuckLake session must create the catalog and the data directory it
names to the acceptance, and the repository's ignore list must not hold a rule the gate selects.

## Risks / Trade-offs

- A test that shells out is slower than one that reads a file. Both tool calls end in seconds at this
  repository's size, and they run once.
- The read of `noxfile.py` follows the session's source rather than executing it, so a session that
  creates the catalog another way would fail the test until it is read and allowed. That is the
  intended direction: the declaration and the session must agree.

## Review

An independent review is required before the archive, on the whole change.
