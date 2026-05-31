# Operational Flags and Commands

Reference-only fallback commands and selected flags. The runbook registry owns live command
authority.

---

## Contract

| Field     | Resolution                                                                                                                          |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Runbook Registry](../../../docs/guides/reference/runbook-registry.md), [Development Guidelines](../../guidelines.md), and config.  |
| Trigger   | The primary runbook is unavailable or a reader needs selected opt-in flags after a decision route is chosen.                        |
| Action    | Use this reference page as reference-only fallback guidance; prefer `di-effect ...` runbook commands whenever available.            |
| Evidence  | Runbook gate output, guideline link check, bundle check, and config/CI evidence for changed flags.                                  |
| Stop      | New public command authority here, stale fallback command, direct module guidance replacing `di-effect ...`, or unowned flag drift. |

---

Env flags (opt-in suites and overrides):

- `DI_EFFECT_PROPERTY_TESTS=1` (property tests)
- `DI_EFFECT_IT_REAL=1` (real connector runs; requires service env)
- `DI_EFFECT_DIFF_BASE=<ref>` (diff coverage base ref override)
- `DI_EFFECT_SNAPSHOT_UPDATE=1` (snapshot updates)

Cache-routing hooks:

- [sitecustomize.py](../../../sitecustomize.py) routes pycache/Hypothesis storage into `var/`.
- `PYTHONPYCACHEPREFIX=var/cache/pycache` must be propagated to tool containers.

Fallback commands (when the [runbook registry](../../../docs/guides/reference/runbook-registry.md)
is unavailable):

```bash
di-effect policy run
di-effect test run
di-effect repo check layout module-layout
di-effect repo epoch python312-readiness --output summary  # Python 3.12 epoch gate
python -m ruff check packages tests examples tools docs conftest.py sitecustomize.py  # Python 3.12 runtime floor
python -m ruff format --check packages/di-effect-core/src/di_effect_core
```
