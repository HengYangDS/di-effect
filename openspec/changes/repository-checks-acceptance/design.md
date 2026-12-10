# Design: Repository Checks Acceptances

## Context

Three declarations carry the capability: `.config/checks/ruff/ruff.toml` (the repository's lint),
`.ethos/profile.toml` (the proof's gates) and `noxfile.py` (the sessions the gates run). Nothing in
`tests/unit/repository/` compared them, and no test proved the two behaviours the scenarios name —
that a silenced rule is reported by the repository's own session, and that a setup which cannot
render fails.

The static gate runs `ruff check --isolated --line-length 100 --select E,F,B,I,UP` over every
authored Python file, tests and examples included. Its rule families sit on its command line inside
ETHOS, not in a file this repository can read.

## Goals / Non-Goals

Goals: each scenario names a test that fails when its clause breaks; where a declaration exists, the
test reads it rather than restating it.

Non-goals: changing a gate or a session; running the DuckLake acceptance in the unit suite.

## Decisions

### D1 — The tests run the tool the scenario names

`an overlong line is reported locally` runs the repository's own Ruff (`python -m ruff`, the locked
0.17.6) with the repository's configuration over a 101-character line passed on standard input
under a path inside `tests/`, so the per-file configuration of the test tree applies. It also reads
the `lint` session and asserts it runs `ruff check` with that configuration. Deleting the session's
check, or silencing `E501` for the test tree, fails it.

`a setup that cannot render fails the proof` reads the task name from the gate's command, writes a
task of that name whose script names a tool that does not exist, and runs the gate's command in that
directory. Measured with mise 2026.12.6: the render fails with "Failed to render task script" and a
non-zero exit. A `mise` replaced by a no-op fails the test.

### D2 — Ruff is installed where the unit suite runs

The behaviour gate syncs the default `test` group and runs pytest on a PATH built from the locked
toolchain, which does not ship Ruff. `ruff==0.17.6` therefore joins the `test` group, and the tests
call `sys.executable -m ruff`, not whatever `ruff` a PATH offers.

### D3 — The gate's rule families are stated once, in the test

`GATE_RULES = ("E", "F", "B", "I", "UP")` and the line length of 100 are restated in the test,
because ETHOS declares them nowhere the repository can read. The test asserts that no entry of the
repository's top-level ignore list or of any per-file ignore belongs to those families. A
preview-only rule is the exception: the gate does not enable preview, so `E203`, which Ruff 0.17.6
runs only in preview, stays ignored and is measured as preview-only by the test itself.

### D4 — The setup and DuckLake tests read the declarations

The setup test reads the gate's command and both pipeline files, asserts each pipeline runs the same
task, and renders it on this tree. The DuckLake test reads the gate's session name, parses that
session with `ast`, and asserts it creates the data directory before the one run it names the
catalog to, that the data path it names is the directory it created, and that the catalog lives under
the same root.

### D5 — The conflict obligation binds to the integration test

`a broken write-conflict obligation fails the proof` names
`tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused`.
That module runs only when the acceptance names a catalog, so a unit test cannot execute it. That
the proof runs it is already proved by `test_ducklake_proof.py`, which this Change does not repeat.

## Risks / Trade-offs

- `GATE_RULES` is a second statement of a fact ETHOS owns. If ETHOS changes its selection, this test
  goes stale silently. It is the smallest statement that makes the rule checkable at all.
- The DuckLake test follows the session's source shape. A session written another way fails the test
  until it is read again; that is the direction the scenario wants.

## Review

An independent review read the whole Change before the archive and found nine things, three of them
blocking. All three were answered in code; the answers are in `tasks.md` §4.
