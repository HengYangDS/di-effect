# Operational Flags and Commands

Env flags (opt-in suites and overrides):

- `DI_EFFECT_PROPERTY_TESTS=1` (property tests)
- `DI_EFFECT_IT_REAL=1` (real connector runs; requires service env)
- `DI_EFFECT_DIFF_BASE=<ref>` (diff coverage base ref override)
- `DI_EFFECT_SNAPSHOT_UPDATE=1` (snapshot updates)

Cache-routing hooks:

- [sitecustomize.py](../../../sitecustomize.py) routes pycache/Hypothesis storage into `var/`.
- `PYTHONPYCACHEPREFIX=var/cache/pycache` must be propagated to tool containers.

Fallback commands (when the
[runbook registry](../../../docs/guides/reference/runbook-registry.md) is unavailable):

```bash
python -m scripts.run.run_policy
python -m scripts.run.run_tests
python -m scripts.checks.check_module_layout
python -m scripts.checks.check_py36_compat  # Python 3.6 syntax gate
python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py  # Python 3.7+
python -m ruff format --check packages/di-effect-core/src/di_effect_core
```
