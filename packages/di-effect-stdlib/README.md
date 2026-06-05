# di-effect-stdlib

Optional utilities for di-effect.

---

## Semantic Planes

- `casting`: `di_effect_stdlib.casting`
- `config`: `di_effect_stdlib.config`
- `constants`: `di_effect_stdlib.constants`
- `interop`: `di_effect_stdlib.interop.collections`, `di_effect_stdlib.interop.headers`,
  `di_effect_stdlib.interop.serialization`, `di_effect_stdlib.interop.validation`
- `io`: `di_effect_stdlib.io`
- `logging`: `di_effect_stdlib.logging`
- `packaging`: `di_effect_stdlib.packaging`
- `resources`: `di_effect_stdlib.resources`
- `runtime`: `di_effect_stdlib.runtime.context`, `di_effect_stdlib.runtime.parallel`,
  `di_effect_stdlib.runtime.system`
- `text`: `di_effect_stdlib.text`
- `typeguards`: `di_effect_stdlib.typeguards`

---

## Usage

```python
import di_effect_stdlib.casting
```

Import explicit submodules; the package root exports no public API. No flat root forwarding modules
are retained.

---

## Optional extras

Optional extras expose adapter capability only. `di_effect_stdlib.config` remains the canonical
environment, file, and layered mapping configuration surface; `config`, `pydantic`, and `validation`
extras add optional loaders or validators without making dynaconf or Pydantic mandatory.

- `bidict`
- `filelock`
- `humanize`
- `inflection`
- `msgpack`
- `msgspec`
- `orjson`
- `pydantic`
- `marshmallow`
- `config`
- `datetime`
- `logging`
- `parallel`
- `validation`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [CHANGELOG.md](../../CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][guide-quick-reference]

[guide-quick-reference]: ../../docs/guides/reference/quick-reference.md
