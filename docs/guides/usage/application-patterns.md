# Core Code Examples - Application Patterns

- **Document version**: 2.0
- **Last Updated**: 2026-03-27
- **Purpose**: Application-Layer Minimization Patterns (24 patterns)
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

## Section Index (Application-Layer Minimization Patterns)

This entry point keeps stable anchors and links to focused companion pages under the same-named
section folder:

- [Document Navigation](#document-navigation)
- [Overview](#overview)
- [Application-Layer Minimization Patterns](#application-layer-minimization-patterns)
- [Example ID Index](#example-id-index)
- [Pattern Categories](#pattern-categories)
- [Version History](#version-history)
- [Maintenance](#maintenance)

For cross-links and navigation, use the section index above.

---

## Document Navigation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)
- **Previous**: [Conventions & Types](conventions-types.md)
- **Next**: None (last module)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

---

## Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)

This section provides reusable patterns that reduce application-layer code while preserving
testability and determinism.

See [Application-Layer Minimization Patterns - SSOT][ref-1] for SSOT decisions.

---

## Registry Module Packs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-2]
- **Example ID**: `APP-MODULE-001`
- **Document references**: [Registry Module Packs - Explicit Registration][ref-3]

```python
from di_effect_core.injector.variants.core import Injector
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
register_data_access(injector, dsn="postgresql://localhost")
```

---

## Typed Config Adapter Boundary

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-4]
- **Example ID**: `APP-CONFIG-001`
- **Document references**: [Typed Config Adapter Boundary][ref-5]

```python
import os
from di_effect_foundation.runtime.attrs import frozen
from di_effect_core.injector.variants.core import Injector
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

---

## Layered BaseConfig Loader

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-6]
- **Example ID**: `APP-CONFIG-002`
- **Document references**: [Typed Config Adapter Boundary][ref-7]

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

---

## DepKey Alias Map - TypeKey \<-> NameKey

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-8]
- **Example ID**: `APP-ALIAS-001`
- **Document references**: [DepKey Alias Map - TypeKey \<-> NameKey][ref-9]

```python
from typing import Dict, Any
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


DB_KEY = NameKey("infra.db.primary")
alias_map: Dict[DepKey, DepKey] = {TypeKey(Database): DB_KEY}

injector = Injector()
injector.register(DB_KEY, lambda: Database("postgresql://localhost"))


def resolve_with_aliases(
    injector: Injector, key: DepKey, aliases: Dict[DepKey, DepKey]
) -> Any:
    return injector.resolve(aliases.get(key, key))


db = resolve_with_aliases(injector, TypeKey(Database), alias_map)
```

---

## Provider Template + Lifecycle Protocol

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-10]
- **Example ID**: `APP-PROVIDER-001`
- **Document references**: [Provider Templates + Lifecycle Protocol][ref-11]

```python
from typing import Any
from di_effect_foundation.runtime.attrs import define, field
from di_effect_core.injector.variants.core import Injector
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

---

## Result Pipeline Composition

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-12]
- **Example ID**: `APP-RESULT-001`
- **Document references**: [Result Pipelines for Business Flow][ref-13]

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

---

## Data-Only Hooks for Debugging

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-14]
- **Example ID**: `APP-HOOKS-001`
- **Document references**: [Data-Only Diagnostics + Hooks][ref-15]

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

---

## Registry Overlays - Environment/Test

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-16]
- **Example ID**: `APP-OVERLAY-001`
- **Document references**: [Registry Composition + Environment Overlays][ref-17]

```python
from di_effect_core.injector.variants.core import Injector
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

---

## Test Harness Pack

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-18]
- **Example ID**: `APP-TEST-001`
- **Document references**: [Test Harness Packs](enterprise-positioning.md#test-harness-packs)

```python
from typing import Callable, Dict
from di_effect_core.injector.variants.core import Injector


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

---

## Optional Adapter Skeleton - Extension-Only

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-19]
- **Example ID**: `APP-ADAPTER-001`
- **Document references**: [Extension Adapters - Optional Integrations][ref-20]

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

---

## Dataframe IO Helpers - CSV/Parquet/Feather

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-21]
- **Example ID**: `APP-DF-IO-001`
- **Document references**: [Distributed Compute](../data-platform/connectors/distributed-compute.md)

```python
import pandas as pd
import polars as pl

from di_effect_data.io.tabular.formats.csv.frame import read_csv, write_csv
from di_effect_data.io.tabular.formats.parquet import read_parquet, write_parquet
from di_effect_data.io.tabular.formats.feather import read_feather, write_feather

df = read_csv("data.csv", pandas_module=pd)
write_csv(df, "snapshot.csv", index=False)

pl_df = read_parquet("data.parquet", polars_module=pl)
write_parquet(pl_df, "snapshot.parquet", compression="zstd")

arrow_tbl = read_feather("data.feather")  # falls back to pyarrow if installed
write_feather(arrow_tbl, "snapshot.feather")
```

---

## Connector Helpers - DB and Streaming

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-22]
- **Example ID**: `APP-CONNECTOR-001`
- **Document references**: [Data Platform Adapters](../data-platform/adapters.md)

```python
from di_effect_adapters.cache.redis import create_redis_client
from di_effect_adapters.database.backends.postgres import create_postgres_connection
from di_effect_orchestration.stream.kafka import create_kafka_consumer

pg = create_postgres_connection("postgres://admin:__SET_ME__@localhost/db")
redis = create_redis_client(url="redis://localhost:6379/0")
consumer = create_kafka_consumer(["events"], bootstrap_servers="localhost:9092")
```

**Notes**:

- Redis URLs can target Redis-protocol engines (for example, Dragonfly).

---

## Package Capability Reuse - Curated Dependencies

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-23]
- **Example ID**: `APP-REUSE-001`
- **Document references**: [Package Capability Reuse - No Bespoke Frameworks][ref-24]

```python
from cachetools import TTLCache, cached
from tenacity import retry, wait_fixed, stop_after_attempt
from di_effect_core.injector.variants.core import Injector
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

---

## Provider Manifest - Data-Driven Registration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-25]
- **Example ID**: `APP-MANIFEST-001`
- **Document references**: [Provider Manifest - Data-Driven Registration][ref-26]

```python
from typing import Callable, Iterable
from di_effect_foundation.runtime.attrs import frozen
from di_effect_core.injector.variants.core import Injector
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

---

## Hook Pack - Single Registration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-27]
- **Example ID**: `APP-HOOK-PACK-001`
- **Document references**: [Hook Packs - Single Registration][ref-28]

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

---

## Bootstrap Blueprint - Explicit Assembly

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Application-Layer Minimization Patterns][ref-29]
- **Example ID**: `APP-BOOT-001`
- **Document references**: [Bootstrap Blueprint - Explicit Assembly][ref-30]

```python
from typing import Iterable
from di_effect_foundation.runtime.attrs import frozen
from di_effect_core.injector.variants.core import Injector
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

---

## Declarative SystemSpec - Composition Root

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-31].

---

## SystemSpec Validation - Deterministic Checks

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-32].

---

## Spec Pack Builder - Pure Data

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-33].

---

## Spec Composition Order - Base -> Env -> Test

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-34].

---

## Validate + Compile - Minimal Pipeline

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-35].

---

## Spec Overlay + Validate + Compile

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-36].

---

## SpecIssue Filter + Format - Minimal Example

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-37].

---

## Spec Fingerprint + Injector Cache - Minimal Example

Complete section:
[Core Code Examples - Application Patterns - SystemSpec and Pipeline Patterns][ref-38].

---

## Application-Layer Minimization Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)

---

## Section Index

This entry point keeps stable anchors and links to focused companion pages under the same-named
section folder:

- [Registry Module Packs](#registry-module-packs)
- [Typed Config Adapter Boundary](#typed-config-adapter-boundary)
- [Layered BaseConfig Loader](#layered-baseconfig-loader)
- [DepKey Alias Map - TypeKey \<-> NameKey](#depkey-alias-map---typekey---namekey)
- [Provider Template + Lifecycle Protocol](#provider-template--lifecycle-protocol)
- [Result Pipeline Composition](#result-pipeline-composition)
- [Data-Only Hooks for Debugging](#data-only-hooks-for-debugging)
- [Registry Overlays - Environment/Test](#registry-overlays---environmenttest)
- [Test Harness Pack](#test-harness-pack)
- [Optional Adapter Skeleton - Extension-Only][ref-39]
- [Dataframe IO Helpers - CSV/Parquet/Feather][ref-40]
- [Connector Helpers - DB and Streaming](#connector-helpers---db-and-streaming)
- [Package Capability Reuse - Curated Dependencies][ref-41]
- [Provider Manifest - Data-Driven Registration][ref-42]
- [Hook Pack - Single Registration](#hook-pack---single-registration)
- [Bootstrap Blueprint - Explicit Assembly](#bootstrap-blueprint---explicit-assembly)
- [Declarative SystemSpec - Composition Root][ref-43]
- [SystemSpec Validation - Deterministic Checks][ref-44]
- [Spec Pack Builder - Pure Data](#spec-pack-builder---pure-data)
- [Spec Composition Order - Base -> Env -> Test][ref-45]
- [Validate + Compile - Minimal Pipeline](#validate--compile---minimal-pipeline)
- [Spec Overlay + Validate + Compile](#spec-overlay--validate--compile)
- [SpecIssue Filter + Format - Minimal Example][ref-46]
- [Spec Fingerprint + Injector Cache - Minimal Example][ref-47]

For cross-links and navigation, use the section index above.

---

## Example ID Index

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)

This module contains 24 Application Pattern Example IDs:

- `APP-MODULE-001`: [Registry Module Packs](#registry-module-packs)
- `APP-CONFIG-001`: [Typed Config Adapter Boundary](#typed-config-adapter-boundary)
- `APP-CONFIG-002`: [Layered BaseConfig Loader](#layered-baseconfig-loader)
- `APP-ALIAS-001`: [DepKey Alias Map - TypeKey \<-> NameKey](#depkey-alias-map---typekey---namekey)
- `APP-PROVIDER-001`:
  [Provider Template + Lifecycle Protocol](#provider-template--lifecycle-protocol)
- `APP-RESULT-001`: [Result Pipeline Composition](#result-pipeline-composition)
- `APP-HOOKS-001`: [Data-Only Hooks for Debugging](#data-only-hooks-for-debugging)
- `APP-OVERLAY-001`: [Registry Overlays - Environment/Test](#registry-overlays---environmenttest)
- `APP-TEST-001`: [Test Harness Pack](#test-harness-pack)
- `APP-ADAPTER-001`: [Optional Adapter Skeleton - Extension-Only][ref-48]
- `APP-DF-IO-001`: [Dataframe IO Helpers - CSV/Parquet/Feather][ref-49]
- `APP-CONNECTOR-001`: [Connector Helpers - DB and Streaming](#connector-helpers---db-and-streaming)
- `APP-REUSE-001`: [Package Capability Reuse - Curated Dependencies][ref-50]
- `APP-MANIFEST-001`: [Provider Manifest - Data-Driven Registration][ref-51]
- `APP-HOOK-PACK-001`: [Hook Pack - Single Registration](#hook-pack---single-registration)
- `APP-BOOT-001`:
  [Bootstrap Blueprint - Explicit Assembly](#bootstrap-blueprint---explicit-assembly)
- `APP-SPEC-001`: [Declarative SystemSpec - Composition Root][ref-52]
- `APP-SPEC-VALID-001`: [SystemSpec Validation - Deterministic Checks][ref-53]
- `APP-SPEC-PACK-001`: [Spec Pack Builder - Pure Data](#spec-pack-builder---pure-data)
- `APP-SPEC-MERGE-001`: [Spec Composition Order - Base -> Env -> Test][ref-54]
- `APP-SPEC-PIPE-001`:
  [Validate + Compile - Minimal Pipeline](#validate--compile---minimal-pipeline)
- `APP-SPEC-OVERLAY-001`: [Spec Overlay + Validate + Compile](#spec-overlay--validate--compile)
- `APP-SPEC-ISSUE-001`: [SpecIssue Filter + Format - Minimal Example][ref-55]
- `APP-SPEC-HASH-001`: [Spec Fingerprint + Injector Cache - Minimal Example][ref-56]

---

## Pattern Categories

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)

---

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

---

## Version History

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)

| Version | Date       | Changes                                                                                        |
| ------- | ---------- | ---------------------------------------------------------------------------------------------- |
| 2.0     | 2026-02-20 | Split from main CODE_EXAMPLES.md; improved formatting and navigation; added pattern categories |
| 1.5     | 2026-02-01 | Original Application-Layer Minimization Patterns section (Section 11)                          |

---

## Maintenance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Code Examples - Application Patterns](application-patterns.md)

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release

[ref-1]: enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-10]: application-patterns.md#application-layer-minimization-patterns
[ref-11]: enterprise-positioning.md#provider-templates--lifecycle-protocol
[ref-12]: application-patterns.md#application-layer-minimization-patterns
[ref-13]: enterprise-positioning.md#result-pipelines-for-business-flow
[ref-14]: application-patterns.md#application-layer-minimization-patterns
[ref-15]: enterprise-positioning.md#data-only-diagnostics--hooks
[ref-16]: application-patterns.md#application-layer-minimization-patterns
[ref-17]: enterprise-positioning.md#registry-composition--environment-overlays
[ref-18]: application-patterns.md#application-layer-minimization-patterns
[ref-19]: application-patterns.md#application-layer-minimization-patterns
[ref-2]: application-patterns.md#application-layer-minimization-patterns
[ref-20]: enterprise-positioning.md#extension-adapters---optional-integrations
[ref-21]: application-patterns.md#application-layer-minimization-patterns
[ref-22]: application-patterns.md#application-layer-minimization-patterns
[ref-23]: application-patterns.md#application-layer-minimization-patterns
[ref-24]: enterprise-positioning.md#package-capability-reuse---no-bespoke-frameworks
[ref-25]: application-patterns.md#application-layer-minimization-patterns
[ref-26]: enterprise-positioning.md#provider-manifest---data-driven-registration
[ref-27]: application-patterns.md#application-layer-minimization-patterns
[ref-28]: enterprise-positioning.md#hook-packs---single-registration
[ref-29]: application-patterns.md#application-layer-minimization-patterns
[ref-3]: enterprise-positioning.md#registry-module-packs---explicit-registration
[ref-30]: enterprise-positioning.md#bootstrap-blueprint---explicit-assembly
[ref-31]: application-patterns/system-spec-and-pipeline-patterns.md#declarative-systemspec---composition-root
[ref-32]: application-patterns/system-spec-and-pipeline-patterns.md#systemspec-validation---deterministic-checks
[ref-33]: application-patterns/system-spec-and-pipeline-patterns.md#spec-pack-builder---pure-data
[ref-34]: application-patterns/system-spec-and-pipeline-patterns.md#spec-composition-order---base---env---test
[ref-35]: application-patterns/system-spec-and-pipeline-patterns.md#validate-and-compile---minimal-pipeline
[ref-36]: application-patterns/system-spec-and-pipeline-patterns.md#spec-overlay---validate-and-compile
[ref-37]: application-patterns/system-spec-and-pipeline-patterns.md#specissue-filter-and-format---minimal-example
[ref-38]: application-patterns/system-spec-and-pipeline-patterns.md#spec-fingerprint-and-injector-cache---minimal-example
[ref-39]: #optional-adapter-skeleton---extension-only
[ref-4]: application-patterns.md#application-layer-minimization-patterns
[ref-40]: #dataframe-io-helpers---csvparquetfeather
[ref-41]: #package-capability-reuse---curated-dependencies
[ref-42]: #provider-manifest---data-driven-registration
[ref-43]: #declarative-systemspec---composition-root
[ref-44]: #systemspec-validation---deterministic-checks
[ref-45]: #spec-composition-order---base---env---test
[ref-46]: #specissue-filter--format---minimal-example
[ref-47]: #spec-fingerprint--injector-cache---minimal-example
[ref-48]: #optional-adapter-skeleton---extension-only
[ref-49]: #dataframe-io-helpers---csvparquetfeather
[ref-5]: enterprise-positioning.md#typed-config-adapter-boundary
[ref-50]: #package-capability-reuse---curated-dependencies
[ref-51]: #provider-manifest---data-driven-registration
[ref-52]: #declarative-systemspec---composition-root
[ref-53]: #systemspec-validation---deterministic-checks
[ref-54]: #spec-composition-order---base---env---test
[ref-55]: #specissue-filter--format---minimal-example
[ref-56]: #spec-fingerprint--injector-cache---minimal-example
[ref-6]: application-patterns.md#application-layer-minimization-patterns
[ref-7]: enterprise-positioning.md#typed-config-adapter-boundary
[ref-8]: application-patterns.md#application-layer-minimization-patterns
[ref-9]: enterprise-positioning.md#depkey-alias-map---typekey---namekey
