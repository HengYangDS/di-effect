# Tests

This directory contains repository test code and tracked fixtures. Generated outputs do not belong
here.

---

## Structure

- `unit/`: fast package- and module-level tests.
- `integration/`: cross-boundary tests and tool-stack integration checks.
- `services/`: tests against started Compose stacks, the end-to-end workflow proof among them; run
  by `nox -s services`, not collected by a default run.
- `property/`: property-based proof suites.
- `benchmarks/`: tracked benchmark inputs and harness guidance.
- `snapshots/`: tracked golden outputs used by tests.

---

## Placement Rules

- Keep test code, fixtures, and tracked snapshots here.
- A Nox session writes its JUnit and coverage reports to `build/runtime/work/nox/<session>/`, or to
  the directory a gate passes in.
- pytest-benchmark keeps its storage under `build/runtime/work/benchmarks`, which the pytest
  settings set, as [benchmarks/README.md](benchmarks/README.md) explains.
- pytest keeps its cache under `build/runtime/tool-cache/pytest`, and Hypothesis its example
  database under `build/runtime/tool-cache/hypothesis`.
- A test session renders terminal output at 240 columns: the pytest settings set `COLUMNS`, so Rich
  does not fall back to 80 columns and break a long path according to the temporary directory.
- Requested test reports go to `build/evidence/tests` unless `DI_EFFECT_TEST_REPORT_DIR` names
  another directory.
- A test run writes nothing else into the checkout. The products write their default output under
  `build/`, and a test that depends on the working directory changes it to `tmp_path`.
  `tests/conftest.py` sets `PYTHONDONTWRITEBYTECODE` before collection, so the interpreters that
  tests start write no bytecode; one started with `-I` ignores the variable and passes `-B` itself.
  The pytest process writes none when started as `python -B -m pytest`, as the Nox sessions do.
- Do not place production runtime code or ad hoc operational scripts here.

---

## Semantic Adjacency

- Mirror owned package or subject names inside each test lane when possible.
- Keep fixtures close to the suite that owns them instead of creating unrelated shared dumping
  grounds.
- Put repo-wide testing policy in [`docs/`](../docs); keep executable proof here.

---

## References

- [benchmarks/README.md](benchmarks/README.md)
- [docs/guides/reference/testing-strategy.md][guide-testing-strategy]

[guide-testing-strategy]: ../docs/guides/reference/testing-strategy.md
