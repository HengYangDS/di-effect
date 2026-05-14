# di-effect-compat

Cross-version adapters for di-effect.

---

## Canonical Modules

- `di_effect_compat.packaging.distribution`
- `di_effect_compat.packaging.resources`
- `di_effect_compat.packaging.toml`
- `di_effect_compat.runtime.attrs`
- `di_effect_compat.runtime.cache`
- `di_effect_compat.runtime.dataclass_transform_compat`
- `di_effect_compat.runtime.dispatch`
- `di_effect_compat.runtime.boundaries.sdk`
- `di_effect_compat.runtime.map_backend`
- `di_effect_compat.stdlib.contextlib`
- `di_effect_compat.stdlib.datetime`
- `di_effect_compat.stdlib.graphlib`
- `di_effect_compat.stdlib.pathlib`
- `di_effect_compat.stdlib.shlex`
- `di_effect_compat.stdlib.strings`
- `di_effect_compat.stdlib.zoneinfo`
- `di_effect_compat.typing.dynamic`

No transitional exception modules remain. New public modules must be introduced through the tracked
python-portability-authority policy. This list mirrors
[`.config/tooling/repo/python_portability_authority.toml`][ref-2].

---

## Usage

```python
import di_effect_compat.runtime.attrs
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `immutables`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [docs/operations/release/CHANGELOG.md](../../docs/operations/release/CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][ref-1]

[ref-1]: ../../docs/guides/reference/quick-reference.md
[ref-2]: ../../.config/tooling/repo/python_portability_authority.toml
