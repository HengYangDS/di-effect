---
subject: di-effect:guides:usage:application-patterns:system-spec-and-pipeline-patterns
role: how-to
state: canonical
relations:
  part_of: ../application-patterns.md
---

# SystemSpec and Pipeline Patterns

Six patterns that describe a system as data, continuing
[Application Patterns](../application-patterns.md). `SystemSpec` and `ProviderSpec` are classes of
the example, not of a package. The six blocks form one module: each block continues the ones above
it, and the module runs as written.

## Declarative SystemSpec - Composition Root

Describe the providers of a system as immutable data and build the injector from that data in one
function. A named dependency uses a `NameKey`: the injector refuses a raw string as a key.

```python
from collections.abc import Callable

from attrs import frozen
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import DepKeyInput
from di_effect_core.keys.core import NameKey
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: DepKeyInput
    provider: Callable[[], object]
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class SystemSpec:
    providers: list[ProviderSpec]
    version: str = "v1"


def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    return injector


DB = NameKey("db")
injector = compile_spec(SystemSpec(providers=[ProviderSpec(DB, lambda: "prod")]))
assert injector.resolve(DB) == "prod"
```

## Spec Pack Builder - Pure Data

A function that returns a `SystemSpec` is a reusable pack. It registers nothing.

```python
class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


def data_access_spec(dsn: str) -> SystemSpec:
    return SystemSpec(
        providers=[ProviderSpec(Database, lambda: Database(dsn), scope=Scope.SINGLETON)]
    )


assert compile_spec(data_access_spec("sqlite://")).resolve(Database).dsn == "sqlite://"
```

## Spec Composition Order - Base -> Env -> Test

Merge specifications in an explicit order. A later entry replaces an earlier one only when it sets
`override=True`.

```python
def merge_in_order(specs: list[SystemSpec]) -> SystemSpec:
    providers: list[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else "v1"
    return SystemSpec(providers=providers, version=version)


base = SystemSpec(providers=[ProviderSpec(DB, lambda: "prod")])
env = SystemSpec(providers=[ProviderSpec(DB, lambda: "staging", override=True)])
test = SystemSpec(providers=[ProviderSpec(DB, lambda: "test", override=True)])

final_spec = merge_in_order([base, env, test])
assert compile_spec(final_spec).resolve(DB) == "test"
```

## SystemSpec Validation - Deterministic Checks

Check a specification before building the injector: a duplicate without override, an override
without a base, a missing required key, a provider that is not callable, a scope that is not a
`Scope`, and an empty version. `key_id` gives each key a stable name.

```python
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key

SPEC_ERR_DUPLICATE = "duplicate_provider"
SPEC_ERR_OVERRIDE = "override_without_base"
SPEC_ERR_MISSING = "missing_provider"
SPEC_ERR_NON_CALLABLE = "non_callable_provider"
SPEC_ERR_INVALID_SCOPE = "invalid_scope"
SPEC_ERR_INVALID_VERSION = "invalid_version"


@frozen
class SpecIssue:
    code: str
    message: str


def validate_spec(spec: SystemSpec, required: list[DepKeyInput]) -> list[SpecIssue]:
    seen: dict[str, int] = {}
    issues: list[SpecIssue] = []

    if not isinstance(spec.version, str) or not spec.version:
        issues.append(SpecIssue(SPEC_ERR_INVALID_VERSION, "spec.version"))

    for idx, item in enumerate(spec.providers):
        name = key_id(normalize_dep_key(item.key))
        if name in seen and not item.override:
            issues.append(SpecIssue(SPEC_ERR_DUPLICATE, f"{name} at {idx}"))
        if name not in seen and item.override:
            issues.append(SpecIssue(SPEC_ERR_OVERRIDE, f"{name} at {idx}"))
        if not callable(item.provider):
            issues.append(SpecIssue(SPEC_ERR_NON_CALLABLE, f"{name} at {idx}"))
        if not isinstance(item.scope, Scope):
            issues.append(SpecIssue(SPEC_ERR_INVALID_SCOPE, f"{name}:{item.scope}"))
        seen[name] = idx

    for key in required:
        name = key_id(normalize_dep_key(key))
        if name not in seen:
            issues.append(SpecIssue(SPEC_ERR_MISSING, name))

    return issues


issues = validate_spec(final_spec, required=[DB])
if issues:
    raise RuntimeError("; ".join(f"{issue.code}:{issue.message}" for issue in issues))
injector = compile_spec(final_spec)

assert [issue.code for issue in validate_spec(env, required=[Database])] == [
    SPEC_ERR_OVERRIDE,
    SPEC_ERR_MISSING,
]
```

## SpecIssue Filter and Format - Minimal Example

Issues are data, so a caller filters and formats them.

```python
def filter_issues(issues: list[SpecIssue], allow_codes: list[str]) -> list[SpecIssue]:
    return [issue for issue in issues if issue.code in allow_codes]


def format_issues(issues: list[SpecIssue]) -> list[str]:
    return [f"{issue.code}:{issue.message}" for issue in issues]


found = validate_spec(env, required=[Database])
messages = format_issues(filter_issues(found, [SPEC_ERR_MISSING]))
assert messages == ["missing_provider:type:__main__.Database"]
```

## Spec Fingerprint and Injector Cache - Minimal Example

Compute a fingerprint of a specification and keep one injector per fingerprint. The caller owns the
cache.

```python
import hashlib
import json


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
            "key": key_id(normalize_dep_key(item.key)),
            "scope": item.scope.value,
            "override": item.override,
            "provider": _provider_id(item.provider),
            "version": spec.version,
        }
        for item in spec.providers
    ]
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def get_injector(spec: SystemSpec, cache: dict[str, Injector]) -> Injector:
    key = fingerprint(spec)
    if key not in cache:
        cache[key] = compile_spec(spec)
    return cache[key]


cache: dict[str, Injector] = {}
assert get_injector(final_spec, cache) is get_injector(final_spec, cache)
assert get_injector(base, cache) is not get_injector(final_spec, cache)
```
