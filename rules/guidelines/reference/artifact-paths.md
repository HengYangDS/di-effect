# Artifact Paths

All generated outputs live under the artifact root (`var/`). This map is project-specific reference.

---

## Contract

| Field     | Resolution                                                                                                                  |
| --------- | --------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [Rules System](../../README.md), and repo artifact/root-layout policy.       |
| Trigger   | A generated output, cache, report, local runtime state, or scratch artifact path is chosen.                                 |
| Action    | Treat this page as reference-only; write generated state under `var/` and follow the owning runbook/config for exact paths. |
| Evidence  | Repo hygiene gates, artifact projection checks, and the runbook or config that owns the generated surface.                  |
| Stop      | Root artifact creation, reference text used as a parallel policy owner, stale runbook link, or a path not owned by `var/`.  |

---

| Path                 | Purpose                                            |
| -------------------- | -------------------------------------------------- |
| `var/artifacts/`     | Generated assets (docs, E2E outputs).              |
| `var/cache/`         | Pycache, pytest, Hypothesis, ruff, mypy caches.    |
| `var/data/`          | Local DBs and snapshots (DuckDB/SQLite).           |
| `var/evidence/`      | Evidence logs from policy/tests/examples.          |
| `var/reports/tests/` | JUnit, coverage.xml, htmlcov, Allure reports.      |
| `var/tools/`         | External tool runtime state (Airflow/Dagster/etc). |
| `var/tmp/`           | Scratch space.                                     |
| `var/venvs/`         | Local virtualenvs.                                 |

Root artifact examples (do not place at repo root; keep under `var/`):

- `.pytest_cache`
- `.coverage*`
- `.hypothesis`
- `.mypy_cache`
- `.ruff_cache`
- `.tox`
- `.venv` / `venv`
- `htmlcov`
- `junit.xml`

Test report outputs (examples):

- [RUN-10](../../../docs/guides/reference/runbook-registry.md#tests) emits `summary.json` +
  `summary.md` under `var/reports/tests/`.
- Allure output defaults to `var/reports/tests/allure-results/` and
  `var/reports/tests/allure-report/`.
- JUnit and coverage XML default to `var/reports/tests/` unless overridden.
