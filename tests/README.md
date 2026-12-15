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
- Benchmark output goes to `build/runtime/work/benchmarks`, as
  [benchmarks/README.md](benchmarks/README.md) shows.
- pytest keeps its cache under `build/runtime/tool-cache/pytest`, and Hypothesis its example
  database under `build/runtime/tool-cache/hypothesis`.
- Requested test reports go to `build/runtime/work/pytest/reports` unless `DI_EFFECT_TEST_REPORT_DIR`
  names another directory.
- A test run writes nothing else into the checkout. `tests/conftest.py` points the products' output
  directories at the session's temporary root through their own variables; a test that depends on
  the working directory changes it to `tmp_path`; a child interpreter started with `-I` also passes
  `-B`, because isolated mode ignores `PYTHONDONTWRITEBYTECODE`.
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
