# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. Three test modules run only when
`DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` are named: the two DuckLake modules
and the research-factor-job acceptance. The proof declares its gates in `.ethos/profile.toml`; a
gate that carries a `command` is judged by its exit code, as the `lint`, `types` and dependency
gates are. A Nox session runs in an environment it syncs from the lock.

## Goals / Non-Goals

**Goals:**

- The proof runs the DuckLake acceptance, the two-process write conflict included, on every full
  proof.
- The catalog and the data directory the acceptance needs are created by the check, not supplied
  by a person or a service.

**Non-Goals:**

- Exercising a Postgres catalog or a Compose stack: `services` owns the stacks the service tests
  start, and a proof gate does not need a Docker daemon.
- Changing the environment the behavior gate runs in: unit tests rely on some optional libraries
  being absent.

## Decisions

### D1 — A SQLite catalog the session creates

The acceptance needs a catalog two processes attach at once. A DuckDB-file catalog cannot serve:
one process holds an exclusive lock on the file, so the second process fails to attach and the
conflict acceptance cannot run at all. A SQLite catalog does: two writers attach, the catalog
refuses the transaction that conflicts at commit, and two concurrent inserts both commit.

Alternatives:

- **DuckDB-file catalog** — refused: its exclusive file lock stops the second process at
  `ATTACH`, so the two-process obligation cannot run.
- **Postgres catalog** — needs a server or a Compose stack, and the proof runs its gates without
  Docker.
- **SQLite catalog** — chosen: no service, multi-process, and the obligation's outcomes hold.

The boundary is stated rather than hidden: the proof does not exercise the Postgres catalog the
guide names. The obligation lives in the catalog's snapshot conflict at commit, which the SQLite
catalog enforces; a defect of the Postgres catalog alone would pass the proof.

### D2 — One dependency group, synced by the session

`duckdb` and `pyarrow` are optional extras, and the `test` group keeps such libraries out because
unit tests rely on some of them being absent. The session syncs `test` and a new `ducklake` group
naming `di-effect-data[duckdb,pyarrow]`, so the behavior gate's environment is unchanged and the
acceptance's libraries exist where the acceptance runs.

### D3 — The session owns the catalog, the data directory and the module list

The session creates a fresh directory under its report root, lets the catalog live there, names
both paths in the two environment variables for the pytest run, and runs the modules a tuple
names. That tuple is the one place the proof's acceptance scope is stated. A repository test
derives the gated set from the calls that make a test run only under the switch — `skip`, `skipif`,
`importorskip` and the `requires_env` marker, naming the switch directly or through a module-level
name bound to it — and asserts that the tuple equals it, so a module added later cannot stay out of
the proof without failing that test.

### D4 — A run that skips everything fails the gate

pytest exits zero when every collected test skips, so a session that named the wrong variable, or
one whose environment lacked the extras, would pass having proven nothing. The session reads the
JUnit report it writes and fails on any skipped test and on a target module that ran no test. The
exit code alone is not the verdict of an acceptance whose tests can skip.

### D5 — The gate names the session and is listed in the proof policy

As with `lint` and `types`, the gate carries a `command` and no providers, and its verdict is the
session's exit code. The gate is named in `proof.code_correctness_gates`; the repository's
`test_proof_gates.py` refuses a gate that is declared but missing from that list.

### D6 — The gate declares its network use

The session's sync resolves locked wheels, and the DuckDB extension is fetched on a host whose
cache does not hold it, so the gate declares `network_policy = "online"` as the dependency audit
does. A host without network fails this gate instead of passing it quietly.

## Risks / Trade-offs

- The first run on a host installs the extras into the session's environment; later runs reuse
  that environment. The gate's timeout covers the first run.
- The extension's `INSTALL` is a no-op when the cache holds it and a download when it does not;
  the gate's network policy admits the download and fails the gate without network.
- A SQLite catalog differs from Postgres at the edges of concurrency; the obligation states the
  acceptance's outcomes, not an implementation of the catalog.
