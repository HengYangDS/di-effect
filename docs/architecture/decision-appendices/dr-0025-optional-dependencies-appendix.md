---
subject: di-effect:decision:dr-0025:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0025-optional-dependencies.md
---

# DR-0025 Appendix

This page holds the loader example of [DR-0025](../../decisions/dr-0025-optional-dependencies.md). It illustrates
the decision and adds nothing to it. The code owns the real behavior: `optional`,
`optional_available` and `require_optional` in
[`optional/core.py`](../../../packages/di-effect-core/src/di_effect_core/optional/core.py).

## Optional loader example

Illustrative only. The record's sketch imported from `di_effect_core.optional`, whose `__init__.py`
is empty; the import names below are the kept module path.

```python
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

dynaconf = optional("dynaconf", ">=3.1.0")

if optional_available(dynaconf):
    settings = dynaconf.Dynaconf(settings_files=["settings.toml"])
else:
    settings = {"feature_flag": False}
```

Notes:

- `optional` resolves once per proxy instance and caches the outcome.
- `.require()` can be used to fail fast with `DependencyError`.
