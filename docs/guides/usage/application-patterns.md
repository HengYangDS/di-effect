---
subject: di-effect:guides:usage:application-patterns
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Application Patterns

Sixteen patterns that keep the assembly code of an application small, each with an example. An
example runs as written unless its section says what it needs.
[Enterprise Positioning](enterprise-positioning.md) gives the reasoning behind the patterns, and
[SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md)
continues with the patterns that describe a whole system as data.

An import names the module that defines the name; a package root holds no code.

## Registry Module Packs

Group the registrations of one area in a function that takes the injector. An application calls the
packs it needs, in the order it chooses; nothing registers on import.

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
assert injector.resolve(UserRepo).db is injector.resolve(Database)
```

## Typed Config Adapter Boundary

Parse the environment once, into a typed object, and register that object. Services depend on
`AppConfig`, not on `os.environ`.

```python
import os

from attrs import frozen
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
assert injector.resolve(AppConfig).timeout_seconds > 0
```

## Layered BaseConfig Loader

`di-effect-stdlib` has a typed configuration class and a loader that layers files, mappings, the
environment and overrides ([DR-0021](../../decisions/dr-0021-config-dsl-syntax-sugar.md)).
`load_config` needs `file_loaders` when `files` is given; `build_config_loaders()` returns the
loaders for `.json`, `.toml` and `.env` files.

```python
import json
import tempfile
from pathlib import Path

from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.loaders.core import load_config
from di_effect_stdlib.config.loaders.dispatch import build_config_loaders


class AppConfig(BaseConfig):
    PORT: int = 8000
    NAME: str = "app"
    DEBUG: bool = False


settings = Path(tempfile.mkdtemp()) / "settings.json"
settings.write_text(json.dumps({"NAME": "billing"}), encoding="utf-8")

config = load_config(
    AppConfig,
    files=[str(settings)],
    file_loaders=build_config_loaders(),
    mappings=[{"DEBUG": True}],
    overrides={"PORT": 9000},
)
assert (config.NAME, config.DEBUG, config.PORT) == ("billing", True, 9000)
```

## DepKey Alias Map - TypeKey \<-> NameKey

`Injector.alias(alias_key, target_key)` makes one key resolve to the registration of another
([DR-0030](../../decisions/dr-0030-dependency-key-policy.md)). Here a type resolves to a named
registration.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


DB_KEY = NameKey("infra.db.primary")

injector = Injector()
injector.register(DB_KEY, lambda: Database("postgresql://localhost"))
injector.alias(TypeKey(Database), DB_KEY)

db = injector.resolve(Database)
assert db is injector.resolve(DB_KEY)
```

## Provider Template + Lifecycle Protocol

The injector calls `__post_init__` on an instance after its factory returns, and `shutdown()` calls
`__pre_destroy__` on each singleton instance that has it.

```python
from attrs import define, field
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


def connect(dsn: str) -> object:
    return object()


@define
class Database:
    dsn: str
    conn: object = field(init=False, default=None)

    def __post_init__(self) -> None:
        self.conn = connect(self.dsn)

    def __pre_destroy__(self) -> None:
        self.conn = None


injector = Injector()
injector.register(
    Database, lambda: Database("sqlite:///:memory:"), scope=Scope.SINGLETON
)

db = injector.resolve(Database)
assert db.conn is not None
injector.shutdown()
assert db.conn is None
```

## Result Pipeline Composition

Chain steps that can fail with `flat_map`. The first failure ends the chain and is returned as a
value ([DR-0028](../../decisions/dr-0028-error-channel-policy.md)).

```python
from di_effect_core.result.base import Result


def validate_user_id(user_id: int) -> Result[ValueError, int]:
    if user_id <= 0:
        return Result.failure(ValueError("user_id must be positive"))
    return Result.success(user_id)


def load_user(user_id: int) -> Result[Exception, dict]:
    return Result.success({"id": user_id, "name": "Alice"})


result = validate_user_id(42).flat_map(load_user)
assert result.is_success() and result.unwrap()["id"] == 42
assert validate_user_id(0).flat_map(load_user).is_failure()
```

## Data-Only Hooks for Debugging

An injector sends its events to the hook manager it was built with, and `injector.hooks` returns it.
`Injector()` and `AsyncInjector()` without `hooks` build a manager of their own, so pass the manager
that holds your plugin. The resolver emits `di.resolve.error` for any exception that a factory
raises ([DR-0027](../../decisions/dr-0027-hook-contracts.md)), and a plugin that raises is logged
and does not stop the resolve.

```python
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.variants.core import Injector

events: list[str] = []


class DebugHooks:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        if event.name != "di.resolve.error":
            return
        events.append(f"resolve_error:{event.payload.get('dependency')}")


class Database:
    def __init__(self) -> None:
        raise ValueError("no connection")


hooks = HookManager()
hooks.register(DebugHooks())

injector = Injector(hooks=hooks)
injector.register(Database)
try:
    injector.resolve(Database)
except ValueError:
    pass
assert events == ["resolve_error:Database"]
```

## Registry Overlays - Environment/Test

Register the base providers first, then replace some with `override=True`. Without `override`, a
second registration of a key raises `ValueError`.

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
assert injector.resolve(Database).name == "fake"
```

## Test Harness Pack

Build each test's injector from the base pack plus the overrides the test names. No injector is
shared between tests.

```python
from collections.abc import Callable

from di_effect_core.injector.variants.core import Injector


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


def register_base(injector: Injector) -> None:
    injector.register(Database, lambda: Database("sqlite://"))


def build_test_injector(overrides: dict[type, Callable[[], object]]) -> Injector:
    injector = Injector()
    register_base(injector)
    for key, provider in overrides.items():
        injector.register(key, provider, override=True)
    return injector


test_injector = build_test_injector({Database: lambda: Database("sqlite:///:memory:")})
assert test_injector.resolve(Database).dsn == "sqlite:///:memory:"
```

## Optional Adapter Skeleton - Extension-Only

`optional(name)` returns a proxy that imports the package on first use
([DR-0025](../../decisions/dr-0025-optional-dependencies.md)). `available` says whether the package
is installed, and `require(feature)` returns the module or raises `DependencyError`.

```python
from typing import Any

from di_effect_core.optional.core import optional

pandas = optional("pandas")


def build_dataframe_adapter() -> Any:
    module = pandas.require("dataframe adapter")

    def to_frame(rows: Any) -> Any:
        return module.DataFrame(rows)

    return to_frame


if pandas.available:
    frame = build_dataframe_adapter()([{"id": 1}])
```

## Dataframe IO Helpers - CSV/Parquet/Feather

The readers and writers of `di-effect-data` take the dataframe module as an argument. This example
needs pandas, polars and pyarrow, and three data files.

```python
import pandas as pd
import polars as pl

from di_effect_data.io.tabular.formats.csv.frame import read_csv, write_csv
from di_effect_data.io.tabular.formats.feather import read_feather, write_feather
from di_effect_data.io.tabular.formats.parquet import read_parquet, write_parquet

df = read_csv("data.csv", pandas_module=pd)
write_csv(df, "snapshot.csv", index=False)

pl_df = read_parquet("data.parquet", polars_module=pl)
write_parquet(pl_df, "snapshot.parquet", compression="zstd")

table = read_feather("data.feather")  # tries pandas, then polars, then pyarrow
write_feather(table, "snapshot.feather")
```

## Connector Helpers - DB and Streaming

This example needs the PostgreSQL, Redis and Kafka client packages and running services.
[Data Platform Adapters](../data-platform/adapters.md) describes the adapters.

```python
from di_effect_adapters.cache.redis import create_redis_client
from di_effect_adapters.database.backends.postgres import create_postgres_connection
from di_effect_adapters.messaging.kafka import create_kafka_consumer

pg = create_postgres_connection("postgres://admin:__SET_ME__@localhost/db")
redis = create_redis_client(url="redis://localhost:6379/0")
consumer = create_kafka_consumer(["events"], bootstrap_servers="localhost:9092")
```

## Package Capability Reuse - Curated Dependencies

Use an existing library for retry and caching and register the service that uses it. `cachetools` is
a dependency of `di-effect-core`; install `tenacity` yourself, since no package of di-effect
declares it.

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

## Provider Manifest - Data-Driven Registration

Describe the providers as data and register them in one loop.

```python
from collections.abc import Callable
from collections.abc import Iterable

from attrs import frozen
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: type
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
assert injector.resolve(Cache) is not injector.resolve(Cache)
```

## Hook Pack - Single Registration

Put the handlers of one concern in one plugin object and register it once.

```python
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.variants.core import Injector

events: list[str] = []


class ObservabilityPack:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        dep_name = event.payload.get("dependency")
        if event.name == "di.resolve.start":
            events.append(f"resolve_start:{dep_name}")
        elif event.name == "di.resolve.end":
            events.append(f"resolve_end:{dep_name}")


class Database:
    pass


hooks = HookManager()
hooks.register(ObservabilityPack())

injector = Injector(hooks=hooks)
injector.register(Database)
injector.resolve(Database)
assert events == ["resolve_start:Database", "resolve_end:Database"]
```

## Bootstrap Blueprint - Explicit Assembly

One function builds the injector from a specification: the providers and the hook plugins.

```python
from collections.abc import Callable
from collections.abc import Iterable

from attrs import frozen
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: type
    provider: Callable[[], object]
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class BootSpec:
    providers: Iterable[ProviderSpec]
    hooks: Iterable[object]


def build_injector(spec: BootSpec) -> Injector:
    hooks = HookManager()
    for plugin in spec.hooks:
        hooks.register(plugin)
    injector = Injector(hooks=hooks)
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    return injector


class Database:
    pass


spec = BootSpec(
    providers=[ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON)],
    hooks=[],
)

injector = build_injector(spec)
assert isinstance(injector.resolve(Database), Database)
```
