# di-effect-foundation

Foundational runtime helpers for di-effect.

---

## Canonical Modules

- `di_effect_foundation.packaging.distribution`
- `di_effect_foundation.packaging.resources`
- `di_effect_foundation.packaging.toml`
- `di_effect_foundation.runtime.attrs`
- `di_effect_foundation.runtime.cache`
- `di_effect_foundation.runtime.dispatch`
- `di_effect_foundation.runtime.boundaries.sdk`
- `di_effect_foundation.runtime.map_backend`
- `di_effect_foundation.stdlib.contextlib`
- `di_effect_foundation.stdlib.datetime`
- `di_effect_foundation.stdlib.graphlib`
- `di_effect_foundation.stdlib.pathlib`
- `di_effect_foundation.stdlib.shlex`
- `di_effect_foundation.stdlib.strings`
- `di_effect_foundation.stdlib.zoneinfo`
- `di_effect_foundation.typing.dynamic`

No transitional exception modules remain. New public modules must be introduced through tracked
package-boundary policy.

---

## Usage

```python
import di_effect_foundation.runtime.attrs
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
