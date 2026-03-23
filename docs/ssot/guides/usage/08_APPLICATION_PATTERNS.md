# Core Code Examples - Application Patterns

- **Document version**: 2.0
- **Last Updated**: 2026-03-01
- **Purpose**: Application-Layer Minimization Patterns (21 patterns)
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)
- **Parent**: [CODE_EXAMPLES Index](01_CODE_EXAMPLES.md)

---

## Section Index

This document is split into focused sections:

- [Document Navigation](08_APPLICATION_PATTERNS/01_DOCUMENT_NAVIGATION.md)
- [Overview](08_APPLICATION_PATTERNS/02_OVERVIEW.md)
- [Application-Layer Minimization
  Patterns](08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- [Example ID Index](08_APPLICATION_PATTERNS/04_EXAMPLE_ID_INDEX.md)
- [Pattern Categories](08_APPLICATION_PATTERNS/05_PATTERN_CATEGORIES.md)
- [Version History](08_APPLICATION_PATTERNS/06_VERSION_HISTORY.md)
- [Maintenance](08_APPLICATION_PATTERNS/07_MAINTENANCE.md)

For cross-links and navigation, use the section index above.

## Document Navigation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)
- **Previous**: [Conventions & Types](../07_CONVENTIONS_TYPES.md)
- **Next**: None (last module)
- **Parent**: [CODE_EXAMPLES Index](../01_CODE_EXAMPLES.md)

## Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)

This section provides reusable patterns that reduce application-layer code while preserving
testability and determinism.

See guides/usage/03_ENTERPRISE_POSITIONING.md §9 for SSOT decisions.

## Registry Module Packs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-MODULE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.1

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


class UserRepo:
    def __init__(self, db: Database) -> None:
        self.db = db


def register_data_access(registry: Injector, dsn: str) -> None:
    registry.register(Database, lambda: Database(dsn), scope=Scope.SINGLETON)
    registry.register(
        UserRepo, lambda: UserRepo(registry.resolve(Database)), scope=Scope.TRANSIENT
    )


injector = Injector()
register_data_access(injector, dsn="postgresql://host")
```

## Typed Config Adapter Boundary

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-CONFIG-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.2

```python
import os
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class AppConfig:
    dsn: str
    timeout_seconds: int


def load_config() -> AppConfig:
    return AppConfig(
        dsn=os.environ.get("DB_DSN", "sqlite:///:memory:"),
        timeout_seconds=int(os.environ.get("DB_TIMEOUT", "30")),
    )


injector = Injector()
injector.register(AppConfig, load_config, scope=Scope.SINGLETON)
```

## Layered BaseConfig Loader

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-CONFIG-002`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.2

```python
from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.loaders.core import load_config


class AppConfig(BaseConfig):
    PORT: int = 8000
    NAME: str = "app"
    DEBUG: bool = False


config = load_config(
    AppConfig,
    files=["settings.json"],
    mappings=[{"DEBUG": True}],
    overrides={"PORT": 9000},
)
```

## DepKey Alias Map - TypeKey \<-> NameKey

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-ALIAS-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.3

```python
from typing import Dict, Any
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


DB_KEY = NameKey("infra.db.primary")
alias_map: Dict[DepKey, DepKey] = {TypeKey(Database): DB_KEY}

injector = Injector()
injector.register(DB_KEY, lambda: Database("postgresql://host"))


def resolve_with_aliases(
    injector: Injector, key: DepKey, aliases: Dict[DepKey, DepKey]
) -> Any:
    return injector.resolve(aliases.get(key, key))


db = resolve_with_aliases(injector, TypeKey(Database), alias_map)
```

## Provider Template + Lifecycle Protocol

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-PROVIDER-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.4

```python
from typing import Any
from di_effect_compat.attrs import define, field
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


def connect(dsn: str) -> object:
    return object()


@define
class Database:
    dsn: str
    conn: object = field(init=False)

    def __post_init__(self) -> Any:
        self.conn = connect(self.dsn)

    def __pre_destroy__(self) -> Any:
        self.conn = None


injector = Injector()
injector.register(
    Database, lambda: Database("sqlite:///:memory:"), scope=Scope.SINGLETON
)
```

## Result Pipeline Composition

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-RESULT-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.5

```python
from di_effect_core.result.base import Result


def validate_user_id(user_id: int) -> Result[ValueError, int]:
    if user_id <= 0:
        return Result.failure(ValueError("user_id must be positive"))
    return Result.success(user_id)


def load_user(user_id: int) -> Result[Exception, dict]:
    return Result.success({"id": user_id, "name": "Alice"})


result = validate_user_id(42).flat_map(load_user)
```

## Data-Only Hooks for Debugging

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-HOOKS-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.6

```python
from typing import List, Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl, get_global_hooks

events: List[str] = []


class DebugHooks:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != "di.resolve.error":
            return
        events.append(f"resolve_error:{event.payload.get('dependency')}")


global_hooks = get_global_hooks()
global_hooks.register(DebugHooks())
```

## Registry Overlays - Environment/Test

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-OVERLAY-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.7

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self) -> None:
        self.name = "prod"


class FakeDatabase(Database):
    def __init__(self) -> None:
        super().__init__()
        self.name = "fake"


def register_base(registry: Injector) -> None:
    registry.register(Database, lambda: Database(), scope=Scope.SINGLETON)


def register_test_overrides(registry: Injector) -> None:
    registry.register(
        Database, lambda: FakeDatabase(), scope=Scope.SINGLETON, override=True
    )


injector = Injector()
register_base(injector)
register_test_overrides(injector)
```

## Test Harness Pack

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-TEST-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.11

```python
from typing import Callable, Dict
from di_effect_core.injector.core import Injector


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


def register_base(injector: Injector) -> None:
    injector.register(Database, lambda: Database("sqlite://"))


def build_test_injector(overrides: Dict[object, Callable[[], object]]) -> Injector:
    injector = Injector()
    register_base(injector)
    for key, provider in overrides.items():
        injector.register(key, provider, override=True)
    return injector
```

## Optional Adapter Skeleton - Extension-Only

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-ADAPTER-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.9

```python
from typing import Any
import importlib


def require_optional(module: str) -> Any:
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise RuntimeError(f"Optional dependency required: {module}") from exc


def build_dataframe_adapter() -> Any:
    pandas = require_optional("pandas")

    def to_frame(rows: Any) -> Any:
        return pandas.DataFrame(rows)

    return to_frame
```

## Dataframe IO Helpers - CSV/Parquet/Feather

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-DF-IO-001`
- **Document references**: guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md

```python
import pandas as pd
import polars as pl

from di_effect_dataframe.io import read_csv, write_csv
from di_effect_dataframe.io import read_parquet, write_parquet
from di_effect_dataframe.io import read_feather, write_feather

df = read_csv("data.csv", pandas_module=pd)
write_csv(df, "snapshot.csv", index=False)

pl_df = read_parquet("data.parquet", polars_module=pl)
write_parquet(pl_df, "snapshot.parquet", compression="zstd")

arrow_tbl = read_feather("data.feather")  # falls back to pyarrow if installed
write_feather(arrow_tbl, "snapshot.feather")
```

## Connector Helpers - DB and Streaming

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-CONNECTOR-001`
- **Document references**: guides/data-platform/03_ADAPTERS.md

```python
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer

pg = create_postgres_connection("postgres://admin:__SET_ME__@host/db")
redis = create_redis_client(url="redis://host:6379/0")
consumer = create_kafka_consumer(["events"], bootstrap_servers="host:9092")
```

**Notes**:

- Redis URLs can target Redis-protocol engines (for example, Dragonfly).

## Package Capability Reuse - Curated Dependencies

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-REUSE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.13

```python
from cachetools import TTLCache, cached
from tenacity import retry, wait_fixed, stop_after_attempt
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

_cache = TTLCache(maxsize=256, ttl=30)


@retry(wait=wait_fixed(0.1), stop=stop_after_attempt(3))
@cached(_cache)
def fetch_user(user_id: int) -> dict:
    return {"id": user_id}


class UserService:
    def get_user(self, user_id: int) -> dict:
        return fetch_user(user_id)


injector = Injector()
injector.register(UserService, lambda: UserService(), scope=Scope.SINGLETON)
```

## Provider Manifest - Data-Driven Registration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-MANIFEST-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.14

```python
from typing import Callable, Iterable
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: object
    provider: Callable[[], object]
    scope: Scope = Scope.SINGLETON
    override: bool = False


def register_manifest(registry: Injector, specs: Iterable[ProviderSpec]) -> None:
    for spec in specs:
        registry.register(
            spec.key, spec.provider, scope=spec.scope, override=spec.override
        )


class Database:
    pass


class Cache:
    pass


manifest = [
    ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON),
    ProviderSpec(Cache, lambda: Cache(), scope=Scope.TRANSIENT),
]

injector = Injector()
register_manifest(injector, manifest)
```

## Hook Pack - Single Registration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-HOOK-PACK-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.15

```python
from typing import List, Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl, get_global_hooks

events: List[str] = []


class ObservabilityPack:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        dep_name = event.payload.get("dependency")
        if event.name == "di.resolve.start":
            events.append(f"resolve_start:{dep_name}")
        elif event.name == "di.resolve.error":
            events.append(f"resolve_error:{dep_name}")


get_global_hooks().register(ObservabilityPack())
```

## Bootstrap Blueprint - Explicit Assembly

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-BOOT-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.16

```python
from typing import Iterable
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.hooks.core import get_global_hooks


@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class BootSpec:
    providers: Iterable[ProviderSpec]
    hooks: Iterable[object]


def build_injector(spec: BootSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    for hook in spec.hooks:
        get_global_hooks().register(hook)
    return injector


class Database:
    pass


spec = BootSpec(
    providers=[ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON)],
    hooks=[],
)

injector = build_injector(spec)
```

## Declarative SystemSpec - Composition Root

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.17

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

## SystemSpec Validation - Deterministic Checks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-VALID-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18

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

## Spec Pack Builder - Pure Data

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-PACK-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.19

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

## Spec Composition Order - Base -> Env -> Test

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-MERGE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.20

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

## Validate + Compile - Minimal Pipeline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-PIPE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18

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

## Spec Overlay + Validate + Compile

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-OVERLAY-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18 and §9.20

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

## SpecIssue Filter + Format - Minimal Example

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
- **Example ID**: `APP-SPEC-ISSUE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18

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

## Spec Fingerprint + Injector Cache - Minimal Example

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization
  Patterns](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)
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

## Application-Layer Minimization Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)

## Section Index

This document is split into focused sections:

- [Registry Module Packs](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/01_REGISTRY_MODULE_PACKS.md)
- [Typed Config Adapter
  Boundary](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/02_TYPED_CONFIG_ADAPTER_BOUNDARY.md)
- [Layered BaseConfig
  Loader](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/03_LAYERED_BASECONFIG_LOADER.md)
- [DepKey Alias Map - TypeKey \<->
  NameKey](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/04_DEPKEY_ALIAS_MAP_TYPEKEY_NAMEKEY.md)
- [Provider Template + Lifecycle
  Protocol](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/05_PROVIDER_TEMPLATE_LIFECYCLE_PROTOCOL.md)
- [Result Pipeline
  Composition](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/06_RESULT_PIPELINE_COMPOSITION.md)
- [Data-Only Hooks for
  Debugging](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/07_DATA_ONLY_HOOKS_FOR_DEBUGGING.md)
- [Registry Overlays -
  Environment/Test](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/08_REGISTRY_OVERLAYS_ENVIRONMENT_TEST.md)
- [Test Harness Pack](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/09_TEST_HARNESS_PACK.md)
- [Optional Adapter Skeleton -
  Extension-Only](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/10_OPTIONAL_ADAPTER_SKELETON_EXTENSION_ONLY.md)
- [Dataframe IO Helpers -
  CSV/Parquet/Feather](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/11_DATAFRAME_IO_HELPERS_CSV_PARQUET_FEATHER.md)
- [Connector Helpers - DB and
  Streaming](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/12_CONNECTOR_HELPERS_DB_AND_STREAMING.md)
- [Package Capability Reuse - Curated
  Dependencies](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/13_PACKAGE_CAPABILITY_REUSE_CURATED_DEPENDENCIES.md)
- [Provider Manifest - Data-Driven
  Registration](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/14_PROVIDER_MANIFEST_DATA_DRIVEN_REGISTRATION.md)
- [Hook Pack - Single
  Registration](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/15_HOOK_PACK_SINGLE_REGISTRATION.md)
- [Bootstrap Blueprint - Explicit
  Assembly](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/16_BOOTSTRAP_BLUEPRINT_EXPLICIT_ASSEMBLY.md)
- [Declarative SystemSpec - Composition
  Root](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/17_DECLARATIVE_SYSTEMSPEC_COMPOSITION_ROOT.md)
- [SystemSpec Validation - Deterministic
  Checks](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/18_SYSTEMSPEC_VALIDATION_DETERMINISTIC_CHECKS.md)
- [Spec Pack Builder - Pure
  Data](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/19_SPEC_PACK_BUILDER_PURE_DATA.md)
- [Spec Composition Order - Base -> Env ->
  Test](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/20_SPEC_COMPOSITION_ORDER_BASE_ENV_TEST.md)
- [Validate + Compile - Minimal
  Pipeline](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/21_VALIDATE_COMPILE_MINIMAL_PIPELINE.md)
- [Spec Overlay + Validate +
  Compile](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/22_SPEC_OVERLAY_VALIDATE_COMPILE.md)
- [SpecIssue Filter + Format - Minimal
  Example](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/23_SPECISSUE_FILTER_FORMAT_MINIMAL_EXAMPLE.md)
- [Spec Fingerprint + Injector Cache - Minimal
  Example](03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/24_SPEC_FINGERPRINT_INJECTOR_CACHE_MINIMAL_EXAMPLE.md)

For cross-links and navigation, use the section index above.

## Example ID Index

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)

This module contains 21 Application Pattern Example IDs:

- `APP-MODULE-001`: Registry Module Packs
- `APP-CONFIG-001`: Typed Config Adapter Boundary
- `APP-CONFIG-002`: Layered BaseConfig Loader
- `APP-ALIAS-001`: DepKey Alias Map - TypeKey \<-> NameKey
- `APP-PROVIDER-001`: Provider Template + Lifecycle Protocol
- `APP-RESULT-001`: Result Pipeline Composition
- `APP-HOOKS-001`: Data-Only Hooks for Debugging
- `APP-OVERLAY-001`: Registry Overlays - Environment/Test
- `APP-TEST-001`: Test Harness Pack
- `APP-ADAPTER-001`: Optional Adapter Skeleton - Extension-Only
- `APP-DF-IO-001`: Dataframe IO Helpers - CSV/Parquet/Feather
- `APP-CONNECTOR-001`: Connector Helpers - DB and Streaming
- `APP-REUSE-001`: Package Capability Reuse - Curated Dependencies
- `APP-MANIFEST-001`: Provider Manifest - Data-Driven Registration
- `APP-HOOK-PACK-001`: Hook Pack - Single Registration
- `APP-BOOT-001`: Bootstrap Blueprint - Explicit Assembly
- `APP-SPEC-001`: Declarative SystemSpec - Composition Root
- `APP-SPEC-VALID-001`: SystemSpec Validation - Deterministic Checks
- `APP-SPEC-PACK-001`: Spec Pack Builder - Pure Data
- `APP-SPEC-MERGE-001`: Spec Composition Order - Base -> Env -> Test
- `APP-SPEC-PIPE-001`: Validate + Compile - Minimal Pipeline
- `APP-SPEC-OVERLAY-001`: Spec Overlay + Validate + Compile
- `APP-SPEC-ISSUE-001`: SpecIssue Filter + Format
- `APP-SPEC-HASH-001`: Spec Fingerprint + Injector Cache

## Pattern Categories

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)

## Configuration Management (3 patterns)

- APP-CONFIG-001, APP-CONFIG-002, APP-ALIAS-001

### Provider Patterns (4 patterns)

- APP-MODULE-001, APP-PROVIDER-001, APP-MANIFEST-001, APP-SPEC-PACK-001

### Testing & Mocking (2 patterns)

- APP-OVERLAY-001, APP-TEST-001

### System Integration (3 patterns)

- APP-ADAPTER-001, APP-DF-IO-001, APP-CONNECTOR-001

### Composition Patterns (5 patterns)

- APP-RESULT-001, APP-REUSE-001, APP-BOOT-001, APP-SPEC-001, APP-SPEC-MERGE-001

### Validation & Diagnostics (4 patterns)

- APP-HOOKS-001, APP-HOOK-PACK-001, APP-SPEC-VALID-001, APP-SPEC-ISSUE-001

### Advanced Spec Patterns (3 patterns)

- APP-SPEC-PIPE-001, APP-SPEC-OVERLAY-001, APP-SPEC-HASH-001

## Version History

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)

| Version | Date       | Changes                                                                                        |
| ------- | ---------- | ---------------------------------------------------------------------------------------------- |
| 2.0     | 2026-02-20 | Split from main CODE_EXAMPLES.md; improved formatting and navigation; added pattern categories |
| 1.5     | 2026-02-01 | Original Application-Layer Minimization Patterns section (Section 11)                          |

## Maintenance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](../08_APPLICATION_PATTERNS.md)

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release
