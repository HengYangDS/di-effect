# Design: Python 3.14 Untokenize Marker Closure

## Decision

Keep Python policy unchanged:

- runtime floor: Python 3.12
- default command-plane interpreter: Python 3.12
- validated maximum: Python 3.14

`docformatter` remains a retireable local formatting helper for Python 3.12 and 3.13 only. The
package-owned wrapper already skips it on Python 3.14, so the dependency authority must stop
installing it for that interpreter.

## Mechanism

Use the existing `tool.di_effect.dev_requirements.markers` grouping in `pyproject.toml` as the SSOT.
Generated `.config/requirements/requirements-dev.txt` and
`.config/requirements/requirements-dev.lock` remain projections from that source through:

```text
di-effect repo requirements dev
uv pip compile --python 3.12 --universal --no-strip-markers
```

The lock must carry `python_full_version < '3.14'` on both `docformatter` and `untokenize`, which
prevents Python 3.14 CI from building an incompatible transitive package while preserving the
formatter for the default Python 3.12 command plane.

## Reuse

Reuse the existing dev-requirements loader, generated manifest, lock workflow, docformatter runtime
guard, and hosted portability proof lane. Do not add a new compatibility wrapper, extra dependency
policy file, or retry-based closure.
