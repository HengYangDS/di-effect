# 11.24 Spec Fingerprint + Injector Cache - Minimal Example

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-SPEC-HASH-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.21

```python
from typing import Dict, List
import hashlib
import json
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = "v1"


def _key_id(key: object) -> str:
    canonical = getattr(key, "canonical", None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)


def _provider_id(provider: object) -> str:
    module = getattr(provider, "__module__", None)
    qual = getattr(provider, "__qualname__", None)
    code = getattr(provider, "__code__", None)
    line = getattr(code, "co_firstlineno", 0) if code else 0
    if module and qual:
        return f"{module}.{qual}:{line}"
    return repr(provider)


def fingerprint(spec: SystemSpec) -> str:
    payload = [
        {
            "key": _key_id(item.key),
            "scope": str(item.scope),
            "override": item.override,
            "provider": _provider_id(item.provider),
            "version": spec.version,
        }
        for item in spec.providers
    ]
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    return injector


def get_injector(spec: SystemSpec, cache: Dict[str, Injector]) -> Injector:
    key = fingerprint(spec)
    if key not in cache:
        cache[key] = compile_spec(spec)
    return cache[key]


cache: Dict[str, Injector] = {}
injector = get_injector(SystemSpec(providers=[], version="v1"), cache)
```

---
