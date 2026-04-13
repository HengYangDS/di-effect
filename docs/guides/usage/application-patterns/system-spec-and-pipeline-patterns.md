# Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Index**: [Usage Guides Index](../README.md)
- **Back**: [Core Code Examples - Application Patterns](../application-patterns.md)
- **Reference map**: [Core Code Examples - Application Patterns](../application-patterns.md)

## Section Index

- [Declarative SystemSpec - Composition Root](#declarative-systemspec---composition-root)
- [SystemSpec Validation - Deterministic Checks](#systemspec-validation---deterministic-checks)
- [Spec Pack Builder - Pure Data](#spec-pack-builder---pure-data)
- [Spec Composition Order - Base -> Env -> Test](#spec-composition-order---base---env---test)
- [Validate and Compile - Minimal Pipeline](#validate-and-compile---minimal-pipeline)
- [Spec Overlay - Validate and Compile](#spec-overlay---validate-and-compile)
- [SpecIssue Filter and Format - Minimal Example](#specissue-filter-and-format---minimal-example)
- [Spec Fingerprint and Injector Cache - Minimal Example](#spec-fingerprint-and-injector-cache---minimal-example)

______________________________________________________________________

## Declarative SystemSpec - Composition Root

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-001`
- **Document references**: [Declarative SystemSpec - Composition Root](../enterprise-positioning.md#declarative-systemspec---composition-root)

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

______________________________________________________________________

## SystemSpec Validation - Deterministic Checks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-VALID-001`
- **Document references**: [Spec Validation and Diagnostics - Deterministic Checks](../enterprise-positioning.md#spec-validation-and-diagnostics---deterministic-checks)

```python
from typing import List
from di_effect_compat.attrs import frozen


@frozen
class SpecIssue:
    code: str
    message: str


def filter_issues(issues: List[SpecIssue], allow_codes: List[str]) -> List[SpecIssue]:
    return [issue for issue in issues if issue.code in allow_codes]


def format_issues(issues: List[SpecIssue]) -> List[str]:
    return [f"{issue.code}:{issue.message}" for issue in issues]


issues = [SpecIssue("duplicate_provider", "db at 0")]
filtered = filter_issues(issues, ["duplicate_provider"])
messages = format_issues(filtered)
```

______________________________________________________________________

## Spec Pack Builder - Pure Data

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-PACK-001`
- **Document references**: [Spec Packs - Pure Data Composition](../enterprise-positioning.md#spec-packs---pure-data-composition)

```python
from typing import List
from di_effect_compat.attrs import frozen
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


def data_access_spec(dsn: str) -> SystemSpec:
    class Database:
        def __init__(self, dsn: str) -> None:
            self.dsn = dsn

    return SystemSpec(
        providers=[ProviderSpec(Database, lambda: Database(dsn), scope=Scope.SINGLETON)]
    )
```

______________________________________________________________________

## Spec Composition Order - Base -> Env -> Test

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-MERGE-001`
- **Document references**: [Spec Composition Order - Base -> Env -> Test](../enterprise-positioning.md#spec-composition-order---base---env---test)

```python
from typing import List
from di_effect_compat.attrs import frozen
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


def merge_in_order(specs: List[SystemSpec]) -> SystemSpec:
    providers: List[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else "v1"
    return SystemSpec(providers=providers, version=version)


base = SystemSpec(providers=[ProviderSpec("db", lambda: "prod")])
env = SystemSpec(providers=[ProviderSpec("db", lambda: "staging", override=True)])
test = SystemSpec(providers=[ProviderSpec("db", lambda: "test", override=True)])

final_spec = merge_in_order([base, env, test])  # base -> env -> test
```

______________________________________________________________________

## Validate and Compile - Minimal Pipeline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-PIPE-001`
- **Document references**: [Spec Validation and Diagnostics - Deterministic Checks](../enterprise-positioning.md#spec-validation-and-diagnostics---deterministic-checks)

```python
from typing import List, Tuple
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


def _key_id(key: object) -> str:
    canonical = getattr(key, "canonical", None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)


def validate_spec(
    spec: SystemSpec, required: List[object]
) -> Tuple[bool, List[SpecIssue]]:
    seen = {}
    errors: List[SpecIssue] = []
    allowed_scopes = {Scope.SINGLETON, Scope.REQUEST, Scope.SESSION, Scope.TRANSIENT}

    if not isinstance(spec.version, str) or not spec.version:
        errors.append(SpecIssue(SPEC_ERR_INVALID_VERSION, "spec.version"))

    for idx, item in enumerate(spec.providers):
        key_id = _key_id(item.key)
        if key_id in seen and not item.override:
            errors.append(SpecIssue(SPEC_ERR_DUPLICATE, f"{key_id} at {idx}"))
        if key_id not in seen and item.override:
            errors.append(SpecIssue(SPEC_ERR_OVERRIDE, f"{key_id} at {idx}"))
        if not callable(item.provider):
            errors.append(SpecIssue(SPEC_ERR_NON_CALLABLE, f"{key_id} at {idx}"))
        if item.scope not in allowed_scopes:
            errors.append(SpecIssue(SPEC_ERR_INVALID_SCOPE, f"{key_id}:{item.scope}"))
        seen[key_id] = idx

    for req in required:
        req_id = _key_id(req)
        if req_id not in seen:
            errors.append(SpecIssue(SPEC_ERR_MISSING, req_id))

    return (len(errors) == 0, errors)


def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    return injector


spec = SystemSpec(providers=[ProviderSpec("db", lambda: object())])
is_valid, issues = validate_spec(spec, required=["db"])
if not is_valid:
    raise RuntimeError("; ".join(f"{issue.code}:{issue.message}" for issue in issues))
injector = compile_spec(spec)
```

______________________________________________________________________

## Spec Overlay - Validate and Compile

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-OVERLAY-001`
- **Document references**: [Spec Validation and Diagnostics - Deterministic Checks](../enterprise-positioning.md#spec-validation-and-diagnostics---deterministic-checks)
  and [Spec Composition Order - Base -> Env -> Test](../enterprise-positioning.md#spec-composition-order---base---env---test)

```python
from typing import List, Tuple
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


def _key_id(key: object) -> str:
    canonical = getattr(key, "canonical", None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)


def merge_in_order(specs: List[SystemSpec]) -> SystemSpec:
    providers: List[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else "v1"
    return SystemSpec(providers=providers, version=version)


def validate_spec(
    spec: SystemSpec, required: List[object]
) -> Tuple[bool, List[SpecIssue]]:
    seen = {}
    errors: List[SpecIssue] = []
    allowed_scopes = {Scope.SINGLETON, Scope.REQUEST, Scope.SESSION, Scope.TRANSIENT}

    if not isinstance(spec.version, str) or not spec.version:
        errors.append(SpecIssue(SPEC_ERR_INVALID_VERSION, "spec.version"))

    for idx, item in enumerate(spec.providers):
        key_id = _key_id(item.key)
        if key_id in seen and not item.override:
            errors.append(SpecIssue(SPEC_ERR_DUPLICATE, f"{key_id} at {idx}"))
        if key_id not in seen and item.override:
            errors.append(SpecIssue(SPEC_ERR_OVERRIDE, f"{key_id} at {idx}"))
        if not callable(item.provider):
            errors.append(SpecIssue(SPEC_ERR_NON_CALLABLE, f"{key_id} at {idx}"))
        if item.scope not in allowed_scopes:
            errors.append(SpecIssue(SPEC_ERR_INVALID_SCOPE, f"{key_id}:{item.scope}"))
        seen[key_id] = idx

    for req in required:
        req_id = _key_id(req)
        if req_id not in seen:
            errors.append(SpecIssue(SPEC_ERR_MISSING, req_id))

    return (len(errors) == 0, errors)


def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    return injector


base = SystemSpec(providers=[ProviderSpec("db", lambda: "prod")])
env = SystemSpec(providers=[ProviderSpec("db", lambda: "staging", override=True)])
test = SystemSpec(providers=[ProviderSpec("db", lambda: "test", override=True)])

final_spec = merge_in_order([base, env, test])  # base -> env -> test
is_valid, issues = validate_spec(final_spec, required=["db"])
if not is_valid:
    raise RuntimeError("; ".join(f"{issue.code}:{issue.message}" for issue in issues))
injector = compile_spec(final_spec)
```

______________________________________________________________________

## SpecIssue Filter and Format - Minimal Example

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-ISSUE-001`
- **Document references**: [Spec Validation and Diagnostics - Deterministic Checks](../enterprise-positioning.md#spec-validation-and-diagnostics---deterministic-checks)

```python
from typing import List
from di_effect_compat.attrs import frozen


@frozen
class SpecIssue:
    code: str
    message: str


def filter_issues(issues: List[SpecIssue], allow_codes: List[str]) -> List[SpecIssue]:
    return [issue for issue in issues if issue.code in allow_codes]


def format_issues(issues: List[SpecIssue]) -> List[str]:
    return [f"{issue.code}:{issue.message}" for issue in issues]


issues = [SpecIssue("duplicate_provider", "db at 0")]
filtered = filter_issues(issues, ["duplicate_provider"])
messages = format_issues(filtered)
```

______________________________________________________________________

## Spec Fingerprint and Injector Cache - Minimal Example

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns](../application-patterns.md#application-layer-minimization-patterns)
- **Example ID**: `APP-SPEC-HASH-001`
- **Document references**: [Spec Fingerprint + Injector Cache](../enterprise-positioning.md#spec-fingerprint--injector-cache)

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
