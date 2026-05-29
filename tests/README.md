# Tests

This directory contains repository test code and tracked fixtures. Generated outputs do not belong
here.

---

## Structure

- `unit/`: fast package- and module-level tests.
- `integration/`: cross-boundary tests and tool-stack integration checks.
- `e2e/`: end-to-end workflow proofs.
- `property/`: property-based proof suites.
- `benchmarks/`: tracked benchmark inputs and harness guidance.
- `snapshots/`: tracked golden outputs used by tests.

---

## Placement Rules

- Keep test code, fixtures, and tracked snapshots here.
- Route JUnit, coverage, Allure, and similar reports to `var/reports/tests/`.
- Route benchmark outputs to `var/benchmarks/`.
- Route transient pytest state to `var/tmp/pytest/` and `var/cache/pytest_cache/`.
- Do not place production runtime code or ad hoc operational scripts here.

---

## Semantic Adjacency

- Mirror owned package or subject names inside each test lane when possible.
- Keep fixtures close to the suite that owns them instead of creating unrelated shared dumping
  grounds.
- Put repo-wide testing policy in [`docs/`](../docs/) and [`rules/`](../rules/); keep executable
  proof here.

---

## References

- [benchmarks/README.md](benchmarks/README.md)
- [docs/guides/reference/testing-strategy.md][guide-testing-strategy]
- [docs/guides/reference/repo-layout.md](../docs/guides/reference/repo-layout.md)

[guide-testing-strategy]: ../docs/guides/reference/testing-strategy.md
