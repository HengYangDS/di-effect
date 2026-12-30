# Tasks

## 1. Core injector

- [x] 1.1 Share request-scope instances across concurrent async resolutions; done when a test
      resolving two dependencies that both use one request-scoped instance returns the same
      object and a later resolve in the same request returns it too.
- [x] 1.2 Include the computation's effect in the plan cache key; done when a test shows a
      cached computation and its `map`ped variant return different results.
- [x] 1.3 Key the global cache by the injector's registry identity; done when a test with two
      injectors registering the same key returns each injector's own instance.
- [x] 1.4 Leave the registry unchanged when a registration fails after the registry write; done
      when a test exceeding `max_graph_size` leaves the dependency unregistered and retry works.
- [x] 1.5 Exclude `display` from `NameKey` identity; done when a test registering
      `NameKey("svc", display="Service")` resolves `NameKey("svc")`.
- [x] 1.6 Flag only ancestor cycles in `safe_encode`; done when a test encoding `[x, x]` keeps
      both copies.
- [x] 1.7 Emit the `di.plan.run` error event for any exception; done when a test whose plan
      raises `DependencyNotFoundError` observes the error event.
- [x] 1.8 Release async scope waiters on any `BaseException`; done when a test whose factory
      raises `KeyboardInterrupt` leaves the waiting caller with the error, not a hang.

## 2. Data kit

- [x] 2.1 Convert the CDC minute token past 24 hours; done when a test with `updated_at=1500`
      produces `2026-01-01T25:00:00` replaced by a valid timestamp `2026-01-02T01:00:00` that
      parses.
- [x] 2.2 Infer DuckDB sink column types from every row and refuse mismatched key sets; done
      when tests with a NULL first row and an int/float mix keep the value and a differing key
      set raises.
- [x] 2.3 Run overwrite (DuckDB, SQLite, RDBMS) in one transaction; done when a test with an
      unbindable value leaves the previous table intact.
- [x] 2.4 Serialise the single-file checkpoint store's read-modify-write; done when a test
      holding the lock shows a second save waits, or a two-writer test keeps both keys.
- [x] 2.5 Give Kafka events a sequence number from partition and offset and keep milliseconds;
      done when two same-second messages get different `source_seq` and checkpointing advances.
- [x] 2.6 Keep leading zeros in CSV type inference; done when `"00700"` stays a string.
- [x] 2.7 Leave a producer-less dataset unowned in the data map; done when a dataset consumed
      only by the second spec does not inherit the first spec's team.
- [x] 2.8 Store every declared output of a multi-output step; done when a step with
      `outputs=("a", "b")` lets the next step read `b`.
- [x] 2.9 Check order-key uniqueness on raw landing; done when duplicate order keys are
      refused before stamping.
- [x] 2.10 Refuse non-integers in `require_positive_int`; done when `-1.5` and `"abc"` raise
      issues.

## 3. Governance and adapters

- [x] 3.1 Fail closed on condition keys the read gateway cannot evaluate; done when a rule with
      `environment` does not admit a read.
- [x] 3.2 Refuse colliding team slugs; done when `"Quant-One"` and `"quant_one"` raise.
- [x] 3.3 Refuse redirects and bound the body in the OAuth bridge; done when a redirect target
      receives nothing and a bad or oversized `Content-Length` returns 400/413.
- [x] 3.4 Store Redis cache values as JSON and clear only own keys; done when a test round-trips
      a value and `clear` leaves another key in place.
- [x] 3.5 Use the transaction connection in SQLAlchemy `fetch_sql`; done when a fetch inside
      `transaction()` does not open a new connection.
- [x] 3.6 Roll back the Postgres event store on failure; done when a failed append leaves the
      connection usable.
- [x] 3.7 Refresh gateway edge keys outside the lock; done when a test with a blocked fetch
      shows a cached-key request is not blocked.
- [x] 3.8 Validate the FTP path before connecting; done when an empty path raises without
      opening a connection.
- [x] 3.9 Share the WSGI helpers between the gateway edge and the OAuth bridge; done when both
      import the one module and the tests pass.
- [x] 3.10 Discard a failed DolphinDB session from the pool and clean up uploaded variables;
      done when an error inside `session_scope` closes the session instead of releasing it.

## 4. Stdlib, CLI and orchestration

- [x] 4.1 Refuse path traversal in resource URIs; done when `pack` `..` raises or resolves
      inside the packs root.
- [x] 4.2 Validate `init-pack --type` as one path component; done when `../../evil_dir` is
      refused with no directory created.
- [x] 4.3 Treat only `None` as the default environment mapping; done when `environ={}` reads
      nothing from the host environment.
- [x] 4.4 Treat an empty environment variable as absent in the environment source; done when
      `PORT=` keeps the default.
- [x] 4.5 Skip a dotenv key without a value; done when a bare `NAME` line leaves the default.
- [x] 4.6 Write files atomically through one helper; done when a simulated failure leaves the
      previous file intact.
- [x] 4.7 Write `doctor` `-` output raw; done when a long JSON line comes out on one line.
- [x] 4.8 Fix `doctor plugins --json` cache hit and cache fill; done when a repeated `--json`
      run prints JSON and fills the cache.
- [x] 4.9 Cast date-only strings to midnight in the stdlib path; done when the stdlib parser
      behaves like the dateutil path.
- [x] 4.10 Refuse booleans in `StreamContext`; done when `partition=True` raises.

Evidence: regression tests in `tests/unit/di_effect_core/test_audit_regressions.py`,
`tests/unit/di_effect_data/test_audit_regressions.py`,
`tests/unit/di_effect_governance/test_audit_regressions.py`,
`tests/unit/di_effect_adapters/test_audit_regressions.py`,
`tests/unit/di_effect_stdlib/test_audit_regressions.py`,
`tests/unit/di_effect_cli/test_audit_regressions.py` and
`tests/unit/di_effect_orchestration/test_audit_regressions.py`; `tests/unit` passed (4,310 tests)
and `ruff check` and `ruff format --check` passed on the lane.

Workflow follow-up, not tasks: archive, proof, landing and Lane retirement.
